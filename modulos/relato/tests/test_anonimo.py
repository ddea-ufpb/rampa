"""AC-2 a AC-4 e AC-7: envio sem login, com captcha e limite por origem."""

import asyncio
import json
import time
from urllib.parse import parse_qs

import httpx
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.config import get_settings
from nucleo.erros import instalar_tratadores
from nucleo.fila import get_redis
from pydantic import SecretStr
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import ConnectionError as RedisForaDoAr
from relato import captcha
from relato.captcha import get_http
from relato.router import router

SEGREDO = "segredo-turnstile-de-teste"
SITE = "rampa.test"
ANONIMO = {
    "latitude": -7.1195,
    "longitude": -34.845,
    "categoria": "rampa",
    "captcha_token": "token-bom",
}
OK = {"success": True, "hostname": SITE, "error-codes": []}


class Cloudflare:
    def __init__(self) -> None:
        self.resposta: object = OK
        self.pedidos: list[dict] = []

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.pedidos.append(parse_qs(request.content.decode()))
        if callable(self.resposta):
            return await self.resposta(request)
        return httpx.Response(200, json=self.resposta)


@pytest.fixture
def cloudflare(monkeypatch):
    monkeypatch.setattr(get_settings(), "turnstile_secret", SecretStr(SEGREDO))
    monkeypatch.setattr(get_settings(), "turnstile_hostnames", [SITE])
    return Cloudflare()


def _cliente(redis, cloudflare) -> AsyncClient:
    app = FastAPI()
    instalar_tratadores(app)
    app.include_router(router)
    http = AsyncClient(transport=httpx.MockTransport(cloudflare))
    app.dependency_overrides[get_redis] = lambda: redis
    app.dependency_overrides[get_http] = lambda: http
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def cliente(redis, stream, cloudflare):
    async with _cliente(redis, cloudflare) as cliente:
        yield cliente


def _de(ip: str) -> dict[str, str]:
    return {"X-Forwarded-For": f"{ip}, 172.70.0.1, 10.1.1.1"}


async def test_aceito_vai_para_a_fila_sem_autor(cliente, redis, stream, cloudflare):
    resposta = await cliente.post("/relatos", json=ANONIMO)
    assert resposta.status_code == 202
    [(_, campos)] = await redis.xrange(stream)
    mensagem = json.loads(campos["dados"])
    assert mensagem["anonimo"] is True
    assert mensagem["autor_id"] is None
    assert "captcha_token" not in mensagem
    assert cloudflare.pedidos == [{"secret": [SEGREDO], "response": ["token-bom"]}]


@pytest.mark.parametrize(
    "resposta",
    [
        {"success": False, "error-codes": ["invalid-input-response"]},
        {"success": False, "error-codes": ["timeout-or-duplicate"]},
        OK | {"hostname": "site-do-atacante.test"},
        {"success": True},
    ],
)
async def test_captcha_ruim_e_422_e_nao_gasta_o_limite(
    cliente, redis, stream, cloudflare, resposta
):
    cloudflare.resposta = resposta
    for _ in range(6):
        recusa = await cliente.post("/relatos", json=ANONIMO)
        assert (recusa.status_code, recusa.json()["codigo"]) == (422, "captcha_invalido")
    assert await redis.xlen(stream) == 0
    cloudflare.resposta = OK
    assert (await cliente.post("/relatos", json=ANONIMO)).status_code == 202


@pytest.mark.parametrize("token", ["", "x" * 2049, "a\x00b"])
async def test_token_ausente_ou_malformado_nem_chega_a_cloudflare(cliente, cloudflare, token):
    resposta = await cliente.post("/relatos", json=ANONIMO | {"captcha_token": token})
    assert resposta.status_code == 422
    assert cloudflare.pedidos == []


async def test_vinte_simultaneos_da_mesma_origem_resultam_em_cinco(cliente, redis, stream):
    respostas = await asyncio.gather(
        *(cliente.post("/relatos", json=ANONIMO, headers=_de("198.51.100.7")) for _ in range(20))
    )
    status = [r.status_code for r in respostas]
    assert (status.count(202), status.count(429)) == (5, 15)
    assert await redis.xlen(stream) == 5
    recusa = next(r for r in respostas if r.status_code == 429)
    assert 1 <= int(recusa.headers["Retry-After"]) <= 3600
    assert recusa.json()["codigo"] == "limite_excedido"


async def test_header_forjado_nao_burla_o_limite(cliente, cloudflare):
    for i in range(5):
        headers = {"X-Forwarded-For": f"1.2.3.{i}, " + _de("198.51.100.7")["X-Forwarded-For"]}
        assert (await cliente.post("/relatos", json=ANONIMO, headers=headers)).status_code == 202
    headers = {"X-Forwarded-For": "8.8.8.8, " + _de("198.51.100.7")["X-Forwarded-For"]}
    assert (await cliente.post("/relatos", json=ANONIMO, headers=headers)).status_code == 429
    assert len(cloudflare.pedidos) == 5  # esgotado: nem consulta a Cloudflare
    outra = await cliente.post("/relatos", json=ANONIMO, headers=_de("198.51.100.8"))
    assert outra.status_code == 202


async def _fora(request):
    raise httpx.ConnectError("sem rota", request=request)


async def _trava(_):
    await asyncio.sleep(60)


async def _html(_):
    return httpx.Response(502, text="<html>")


@pytest.mark.parametrize(
    "resposta",
    [
        {"success": False, "error-codes": ["internal-error"]},
        {"success": False, "error-codes": ["invalid-input-secret"]},
        {"success": False},
        {"success": "true", "hostname": SITE},
        [],
        _fora,
        _trava,
        _html,
    ],
)
async def test_captcha_sem_verificacao_e_503_nunca_202(
    cliente, redis, stream, cloudflare, monkeypatch, caplog, resposta
):
    monkeypatch.setattr(captcha, "TIMEOUT_S", 0.3)
    cloudflare.resposta = resposta
    recusa = await cliente.post("/relatos", json=ANONIMO)
    assert (recusa.status_code, recusa.json()["codigo"]) == (503, "captcha_indisponivel")
    assert await redis.xlen(stream) == 0
    assert caplog.text
    assert SEGREDO not in caplog.text
    assert "token-bom" not in caplog.text


@pytest.mark.parametrize("segredo", [None, SecretStr("")])
async def test_segredo_ausente_e_503_com_log(cliente, cloudflare, monkeypatch, caplog, segredo):
    monkeypatch.setattr(get_settings(), "turnstile_secret", segredo)
    assert (await cliente.post("/relatos", json=ANONIMO)).status_code == 503
    assert "TURNSTILE_SECRET ausente" in caplog.text
    assert cloudflare.pedidos == []


async def test_redis_fora_e_503(cloudflare):
    fora = Redis.from_url(
        "redis://203.0.113.1:6379/0", socket_connect_timeout=2, retry=Retry(NoBackoff(), 0)
    )
    inicio = time.monotonic()
    async with _cliente(fora, cloudflare) as cliente:
        assert (await cliente.post("/relatos", json=ANONIMO)).status_code == 503
    assert time.monotonic() - inicio < 6


async def test_falha_ao_enfileirar_devolve_a_vaga(cliente, redis, monkeypatch):
    async def xadd(*_, **__):
        raise RedisForaDoAr

    with monkeypatch.context() as m:
        m.setattr(redis, "xadd", xadd)
        for _ in range(6):
            assert (await cliente.post("/relatos", json=ANONIMO)).status_code == 503
    assert (await cliente.post("/relatos", json=ANONIMO)).status_code == 202


async def test_chaves_do_redis_nao_trazem_ip(cliente, redis, limites_isolados):
    await cliente.post("/relatos", json=ANONIMO, headers=_de("198.51.100.7"))
    chaves = await redis.keys(f"{limites_isolados}:*")
    assert len(chaves) == 2
    assert not any("198.51" in chave for chave in chaves)


async def test_captchas_ruins_em_serie_param_de_chegar_a_cloudflare(cliente, cloudflare):
    cloudflare.resposta = {"success": False, "error-codes": ["invalid-input-response"]}
    status = [(await cliente.post("/relatos", json=ANONIMO)).status_code for _ in range(40)]
    assert status == [422] * 30 + [429] * 10
    assert len(cloudflare.pedidos) == 30
