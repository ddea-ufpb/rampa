"""Roda a carga de POST /api/relatos na stack local e confere que nenhum 202 se perdeu (AC-8).

Cria usuários temporários, roda o Locust, espera a fila esvaziar, compara os ids aceitos com as
linhas gravadas e apaga tudo o que criou. Só aceita API, banco e Redis locais.
"""

import asyncio
import csv
import json
import math
import os
import secrets
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

RAIZ = Path(__file__).resolve().parent.parent
LOCAIS = {"localhost", "127.0.0.1"}
# Mesmo padrão do docker-compose.yml: o token precisa valer na API do container.
SEGREDO_LOCAL = "somente-desenvolvimento-local-nao-usar-em-producao"

_env = {**dotenv_values(RAIZ / ".env"), **os.environ}
os.environ["JWT_SECRET"] = _env.get("JWT_SECRET") or SEGREDO_LOCAL

from nucleo.auth import emitir_token  # noqa: E402
from nucleo.config import get_settings  # noqa: E402
from nucleo.db import get_engine  # noqa: E402
from nucleo.fila import criar_redis  # noqa: E402
from nucleo.modelos import PapelUsuario, Relato, Usuario  # noqa: E402
from redis.asyncio import Redis  # noqa: E402
from relato.envio import STREAM  # noqa: E402
from relato.senhas import gerar_hash  # noqa: E402
from sqlalchemy import delete, insert, select  # noqa: E402

API = f"http://127.0.0.1:{_env.get('RAMPA_API_PORT') or 58000}"
VAZAO = int(_env.get("VAZAO") or 500)
DURACAO_S = int(_env.get("DURACAO_S") or 60)
SUBIDA_S = 5
RELATOS_POR_CONTA = 50  # abaixo do limite de 60 por hora
FALHAS = "relatos:falhas"


def _exigir_local() -> None:
    ajustes = get_settings()
    for nome, url in [("banco", ajustes.database_url), ("Redis", ajustes.redis_url)]:
        if urlsplit(url).hostname not in LOCAIS:
            sys.exit(f"Recusado: o {nome} configurado não é local.")


def _locust(tokens: list[str], pasta: Path) -> tuple[dict[str, str], list[str]]:
    ids, entrada = pasta / "ids.json", pasta / "tokens.json"
    entrada.write_text(json.dumps(tokens))
    subprocess.run(
        [
            *(sys.executable, "-m", "locust", "-f", str(RAIZ / "carga/locustfile_relato.py")),
            *("--headless", "--host", API, "--users", str(VAZAO)),
            *("--spawn-rate", str(VAZAO // SUBIDA_S), "--run-time", f"{DURACAO_S + SUBIDA_S + 5}s"),
            # As estatísticas começam depois da subida; os ids incluem a subida.
            *("--reset-stats", "--stop-timeout", "10", "--only-summary"),
            *("--csv", str(pasta / "r"), "--exit-code-on-error", "0"),
        ],
        env={**os.environ, "CARGA_TOKENS": str(entrada), "CARGA_IDS": str(ids)},
        check=True,
    )
    with open(pasta / "r_stats.csv") as arquivo:
        [linha] = [x for x in csv.DictReader(arquivo) if x["Name"] == "Aggregated"]
    return linha, json.loads(ids.read_text())


async def _gravados(autores: list[uuid.UUID]) -> set[str]:
    async with get_engine().connect() as conexao:
        linhas = await conexao.scalars(select(Relato.id).where(Relato.autor_id.in_(autores)))
        return {str(i) for i in linhas}


async def _esvaziar(redis: Redis) -> float:
    inicio = time.monotonic()
    while await redis.xlen(STREAM) and time.monotonic() - inicio < 120:
        await asyncio.sleep(0.5)
    return time.monotonic() - inicio


async def _limpar(redis: Redis, autores: list[uuid.UUID]) -> None:
    """Só depois de a fila esvaziar: sem o autor, os relatos pendentes virariam falhas."""
    await _esvaziar(redis)
    if await redis.xlen(STREAM):
        print("Fila ainda cheia: dados mantidos. Apague depois os usuários carga-*@example.com.")
    else:
        async with get_engine().begin() as conexao:
            await conexao.execute(delete(Relato).where(Relato.autor_id.in_(autores)))
            await conexao.execute(delete(Usuario).where(Usuario.id.in_(autores)))
    await get_engine().dispose()
    await redis.aclose()


async def main() -> int:
    _exigir_local()
    redis = criar_redis(timeout_s=5)
    if await redis.xlen(STREAM):
        sys.exit("A fila local não está vazia; espere o consumidor antes de medir.")
    falhas_antes = await redis.xlen(FALHAS)
    autores = [uuid.uuid4() for _ in range(math.ceil(VAZAO * (DURACAO_S + 20) / RELATOS_POR_CONTA))]
    senha_hash = await gerar_hash(secrets.token_urlsafe(24))
    async with get_engine().begin() as conexao:
        await conexao.execute(
            insert(Usuario),
            [
                {"id": i, "email": f"carga-{i}@example.com", "senha_hash": senha_hash}
                for i in autores
            ],
        )
    try:
        tokens = [emitir_token(i, PapelUsuario.CIDADAO) for i in autores]
        with tempfile.TemporaryDirectory() as pasta:
            linha, aceitos = await asyncio.to_thread(_locust, tokens, Path(pasta))
        espera = await _esvaziar(redis)
        fila = await redis.xlen(STREAM)
        gravados = await _gravados(autores)
        falhas = await redis.xlen(FALHAS) - falhas_antes
    finally:
        await _limpar(redis, autores)

    vazao, erros = float(linha["Requests/s"]), int(linha["Failure Count"])
    print(f"vazão média        {vazao:.0f} req/s (pedida: {VAZAO})")
    print(f"janela medida      {int(linha['Request Count']) / vazao:.0f} s")
    print(f"requisições        {linha['Request Count']}, {erros} com falha")
    print(f"p50 / p95 / p99    {linha['50%']} / {linha['95%']} / {linha['99%']} ms")
    print(f"aceitos (202)      {len(aceitos)}, com a subida")
    print(f"gravados           {len(gravados)}; fila vazia após {espera:.1f} s")
    print(f"fila / falhas      {fila} / {falhas}")
    ok = (
        bool(aceitos)
        and set(aceitos) == gravados
        and not (erros or fila or falhas)
        and vazao >= 0.95 * VAZAO
    )
    print("RESULTADO          " + ("meta atingida" if ok else "META NÃO ATINGIDA"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
