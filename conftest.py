"""Fixtures de nucleo, api e módulos: banco `<db>_test` migrado e cada teste numa transação.

Os testes de schema exigem o PostGIS do docker compose (`make up`). Se o banco não estiver
acessível, a suíte falha — a menos que RAMPA_SKIP_DB=1, caso em que esses testes são pulados.
"""

import asyncio
import os
from pathlib import Path

# Antes de qualquer leitura de Settings: os testes não dependem do .env de quem roda.
os.environ.setdefault("JWT_SECRET", "segredo-somente-para-testes-automatizados")

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from nucleo.config import get_settings
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, create_async_engine

ALEMBIC_INI = Path(__file__).resolve().parent / "nucleo" / "alembic.ini"


def _urls() -> tuple[str, str]:
    base = make_url(get_settings().database_url)
    teste = base.set(database=f"{base.database}_test")
    return base.render_as_string(hide_password=False), teste.render_as_string(hide_password=False)


async def _recriar_banco(url_base: str, nome: str) -> None:
    # Conecta por partes: a query normalizada (ssl=...) não é DSN libpq válido para o asyncpg.
    url = make_url(url_base)
    conexao = await asyncpg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        database=url.database,
        ssl=url.query.get("ssl"),
        timeout=5,
    )
    try:
        await conexao.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')
        await conexao.execute(f'CREATE DATABASE "{nome}"')
    finally:
        await conexao.close()


@pytest.fixture(scope="session")
def url_banco_teste() -> str:
    url_base, url_teste = _urls()
    try:
        asyncio.run(_recriar_banco(url_base, make_url(url_teste).database))
    except (OSError, asyncpg.PostgresError) as erro:
        if os.environ.get("RAMPA_SKIP_DB") == "1":
            pytest.skip(f"banco indisponível e RAMPA_SKIP_DB=1: {erro}")
        raise RuntimeError(
            f"PostGIS inacessível em {make_url(url_base).render_as_string()} — rode `make up`"
        ) from erro
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = url_teste
    command.upgrade(config, "head")
    return url_teste


@pytest.fixture(scope="session")
async def engine_teste(url_banco_teste: str):
    engine = create_async_engine(url_banco_teste)
    yield engine
    await engine.dispose()


@pytest.fixture
async def conn(engine_teste) -> AsyncConnection:
    """Conexão dentro de uma transação desfeita ao fim do teste."""
    async with engine_teste.connect() as conexao:
        transacao = await conexao.begin()
        try:
            yield conexao
        finally:
            await transacao.rollback()


@pytest.fixture
async def sessao(conn) -> AsyncSession:
    """Sessão sobre `conn`: commit do código testado vira savepoint e é desfeito no fim do teste."""
    async with AsyncSession(
        bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    ) as sessao:
        yield sessao
