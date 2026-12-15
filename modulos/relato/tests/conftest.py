"""Redis real com stream exclusivo por teste, e banco com commits de verdade para o consumidor."""

import os
import uuid

import pytest
from nucleo.fila import criar_redis
from nucleo.modelos import Relato, Usuario
from redis.exceptions import RedisError
from relato import envio
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker

from nucleo import limites


@pytest.fixture
async def redis():
    cliente = criar_redis(timeout_s=5)
    try:
        await cliente.ping()
    except (RedisError, OSError):
        if os.environ.get("RAMPA_SKIP_DB") == "1":
            pytest.skip("Redis indisponível e RAMPA_SKIP_DB=1")
        raise
    yield cliente
    await cliente.aclose()


@pytest.fixture(autouse=True)
def limites_isolados(monkeypatch):
    """Chaves exclusivas por teste: execuções seguidas da suíte não somam tentativas."""
    prefixo = f"teste:{uuid.uuid4().hex}"
    monkeypatch.setattr(limites, "_chave", lambda lim, origem: f"{prefixo}:{lim.nome}:{origem}")
    yield prefixo
    limites._bloqueios.clear()
    limites._contagens.clear()


@pytest.fixture
async def stream(redis, monkeypatch):
    nome = f"teste:{uuid.uuid4().hex}"
    monkeypatch.setattr(envio, "STREAM", nome)
    yield nome
    await redis.delete(nome, f"{nome}:falhas")


@pytest.fixture
async def sessoes(engine_teste):
    """Sessões independentes, com commit real; o banco de teste é limpo no fim."""
    fabrica = async_sessionmaker(engine_teste, expire_on_commit=False)
    yield fabrica
    async with fabrica.begin() as sessao:
        await sessao.execute(delete(Relato))
        await sessao.execute(delete(Usuario))
