"""AC-1 (até o stream), AC-2 e AC-7: POST /relatos."""

import asyncio
import json
import time
import uuid

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.auth import emitir_token
from nucleo.erros import instalar_tratadores
from nucleo.fila import get_redis
from nucleo.modelos import PapelUsuario
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from relato.router import router

VALIDO = {"latitude": -7.1195, "longitude": -34.845, "categoria": "rampa"}
AUTOR = uuid.uuid4()


def _cliente(redis) -> AsyncClient:
    app = FastAPI()
    instalar_tratadores(app)
    app.include_router(router)
    app.dependency_overrides[get_redis] = lambda: redis
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {emitir_token(AUTOR, PapelUsuario.CIDADAO)}"},
    )


@pytest.fixture
async def cliente(redis, stream):
    async with _cliente(redis) as cliente:
        yield cliente


async def test_aceito_so_depois_de_enfileirado(cliente, redis, stream):
    corpo = VALIDO | {"descricao": "  Rampa íngreme  ", "captcha_token": "ignorado"}
    resposta = await cliente.post("/relatos", json=corpo)
    assert resposta.status_code == 202
    assert set(resposta.json()) == {"id", "status"}
    assert resposta.json()["status"] == "pendente"
    [(_, campos)] = await redis.xrange(stream)
    mensagem = json.loads(campos["dados"])
    assert mensagem["id"] == resposta.json()["id"]
    assert mensagem["autor_id"] == str(AUTOR)
    assert mensagem["anonimo"] is False
    assert mensagem["descricao"] == "Rampa íngreme"
    assert "captcha_token" not in mensagem


@pytest.mark.parametrize(
    "corpo",
    [
        {"latitude": -7.1, "longitude": -34.8},
        VALIDO | {"categoria": "escada"},
        VALIDO | {"latitude": 0, "longitude": 0},
        VALIDO | {"latitude": -0.0, "longitude": 0.0},
        VALIDO | {"latitude": 90.1},
        VALIDO | {"longitude": -180.1},
        VALIDO | {"latitude": "-7.1"},
        VALIDO | {"latitude": True},
        VALIDO | {"latitude": 10**400},
        VALIDO | {"descricao": "x" * 501},
        VALIDO | {"descricao": "a\x00b"},
        VALIDO | {"descricao": None},
        VALIDO | {"autor_id": str(uuid.uuid4())},
        VALIDO | {"status": "aprovado"},
    ],
)
async def test_fora_do_contrato_e_422_e_nao_enfileira(cliente, redis, stream, corpo):
    resposta = await cliente.post("/relatos", json=corpo)
    assert resposta.status_code == 422
    assert set(resposta.json()) == {"detalhe", "codigo"}
    assert await redis.xlen(stream) == 0


@pytest.mark.parametrize(
    "cru",
    [
        b'{"latitude": NaN, "longitude": -34.8, "categoria": "rampa"}',
        b'{"latitude": -7.1, "longitude": Infinity, "categoria": "rampa"}',
        b'{"latitude": -7.1, "longitude": -34.8, "categoria": "rampa", "descricao": "\\ud800"}',
    ],
)
async def test_json_fora_do_padrao_e_422(cliente, redis, stream, cru):
    resposta = await cliente.post(
        "/relatos", content=cru, headers={"Content-Type": "application/json"}
    )
    assert resposta.status_code == 422
    assert await redis.xlen(stream) == 0


async def test_token_invalido_e_401(cliente, redis, stream):
    resposta = await cliente.post("/relatos", json=VALIDO, headers={"Authorization": "Bearer x"})
    assert resposta.status_code == 401
    assert await redis.xlen(stream) == 0


# 203.0.113.1 (TEST-NET-3) não responde: exercita o timeout, não a recusa imediata.
@pytest.mark.parametrize("url", ["redis://127.0.0.1:1/0", "redis://203.0.113.1:6379/0"])
async def test_redis_fora_e_503_em_ate_3s(url):
    fora = Redis.from_url(url, socket_connect_timeout=2, retry=Retry(NoBackoff(), 0))
    inicio = time.monotonic()
    async with _cliente(fora) as cliente:
        resposta = await cliente.post("/relatos", json=VALIDO)
    assert resposta.status_code == 503
    assert resposta.json()["codigo"] == "fila_indisponivel"
    assert time.monotonic() - inicio < 3


async def test_rajada_acima_do_pool_espera_em_vez_de_falhar(cliente, redis, stream):
    tokens = [emitir_token(uuid.uuid4(), PapelUsuario.CIDADAO) for _ in range(10)]
    respostas = await asyncio.gather(
        *(
            cliente.post(
                "/relatos", json=VALIDO, headers={"Authorization": f"Bearer {tokens[i % 10]}"}
            )
            for i in range(300)
        )
    )
    assert {r.status_code for r in respostas} == {202}
    assert await redis.xlen(stream) == 300


async def test_conta_para_em_60_por_hora_sem_afetar_outra(cliente, redis, stream):
    respostas = await asyncio.gather(*(cliente.post("/relatos", json=VALIDO) for _ in range(70)))
    status = [r.status_code for r in respostas]
    assert (status.count(202), status.count(429)) == (60, 10)
    assert await redis.xlen(stream) == 60
    recusa = next(r for r in respostas if r.status_code == 429)
    assert 1 <= int(recusa.headers["Retry-After"]) <= 3600
    outra = {"Authorization": f"Bearer {emitir_token(uuid.uuid4(), PapelUsuario.CIDADAO)}"}
    assert (await cliente.post("/relatos", json=VALIDO, headers=outra)).status_code == 202


async def test_fila_fora_nao_gasta_o_limite_da_conta(cliente, redis, monkeypatch):
    async def xadd(*_, **__):
        raise OSError

    with monkeypatch.context() as m:
        m.setattr(redis, "xadd", xadd)
        for _ in range(61):
            assert (await cliente.post("/relatos", json=VALIDO)).status_code == 503
    assert (await cliente.post("/relatos", json=VALIDO)).status_code == 202
