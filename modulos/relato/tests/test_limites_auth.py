"""AC-5 a AC-7: limites de login e registro e teto da fila de hash."""

import asyncio
import threading
import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.db import get_session
from nucleo.erros import ErroApi, instalar_tratadores
from nucleo.fila import get_redis
from nucleo.modelos import PapelUsuario, Usuario
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from relato import protecao, router, senhas

SENHA = "uma senha longa"
EMAIL = "ana@example.com"


def _de(ip: str) -> dict[str, str]:
    return {"X-Forwarded-For": f"{ip}, 172.70.0.1, 10.1.1.1"}


A, B = _de("198.51.100.7"), _de("198.51.100.8")


def _app(sessao, redis) -> AsyncClient:
    app = FastAPI()
    instalar_tratadores(app)
    app.include_router(router.router)
    app.dependency_overrides[get_session] = lambda: sessao
    app.dependency_overrides[get_redis] = lambda: redis
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def cliente(sessao, redis):
    async with _app(sessao, redis) as cliente:
        yield cliente


async def _post(cliente, rota, email=EMAIL, senha=SENHA, headers=A):
    return await cliente.post(
        f"/auth/{rota}", json={"email": email, "senha": senha}, headers=headers
    )


async def test_dez_erros_bloqueiam_a_conta_so_naquela_origem(cliente):
    assert (await _post(cliente, "registro")).status_code == 201
    for _ in range(10):
        assert (await _post(cliente, "login", senha="senha errada")).status_code == 401
    bloqueio = await _post(cliente, "login", email="ANA@example.com")
    assert bloqueio.status_code == 429
    assert 1 <= int(bloqueio.headers["Retry-After"]) <= 900
    assert (await _post(cliente, "login", headers=B)).status_code == 200


async def test_login_certo_nao_conta_como_erro(cliente):
    await _post(cliente, "registro")
    for _ in range(12):
        assert (await _post(cliente, "login")).status_code == 200


async def test_trinta_erros_bloqueiam_a_origem_em_qualquer_conta(cliente):
    for i in range(30):
        assert (await _post(cliente, "login", email=f"u{i}@example.com")).status_code == 401
    assert (await _post(cliente, "login", email="outra@example.com")).status_code == 429
    assert (await _post(cliente, "login", email="outra@example.com", headers=B)).status_code == 401


async def test_rajada_de_senhas_nao_passa_do_limite(redis, monkeypatch):
    async def recusar(*_):
        await asyncio.sleep(0.05)
        raise ErroApi(401, "x", "credenciais_invalidas")

    monkeypatch.setattr(router, "autenticar", recusar)
    async with _app(None, redis) as cliente:
        respostas = await asyncio.gather(*(_post(cliente, "login") for _ in range(40)))
    status = [r.status_code for r in respostas]
    assert (status.count(401), status.count(503)) == (protecao.MAX_SIMULTANEOS, 34)
    async with _app(None, redis) as cliente:
        status = [(await _post(cliente, "login")).status_code for _ in range(8)]
    assert (status.count(401), status.count(429)) == (10 - protecao.MAX_SIMULTANEOS, 4)


async def test_uma_origem_nao_ocupa_a_fila_de_todos(redis, monkeypatch):
    """Logins certos em laço não derrubam o login de quem vem de outra origem."""
    solta = asyncio.Event()

    admitidos = 0

    async def esperar(*_):
        nonlocal admitidos
        admitidos += 1
        await solta.wait()
        raise ErroApi(401, "x", "credenciais_invalidas")

    monkeypatch.setattr(router, "autenticar", esperar)
    async with _app(None, redis) as cliente:
        ataque = [
            asyncio.create_task(_post(cliente, "login", email=f"a{i}@example.com"))
            for i in range(40)
        ]
        async with asyncio.timeout(10):
            while sum(t.done() for t in ataque) + admitidos < 40:
                await asyncio.sleep(0.01)
        assert admitidos == protecao.MAX_SIMULTANEOS
        vitima = asyncio.create_task(_post(cliente, "login", headers=B))
        async with asyncio.timeout(10):
            while admitidos == protecao.MAX_SIMULTANEOS and not vitima.done():
                await asyncio.sleep(0.01)
        assert not vitima.done()  # foi admitida
        solta.set()
        assert (await vitima).status_code == 401
        await asyncio.gather(*ataque)
    assert not protecao._simultaneos


async def test_logins_certos_em_laco_tem_teto(redis, monkeypatch):
    async def ok(*_):
        return Usuario(id=uuid.uuid4(), papel=PapelUsuario.CIDADAO)

    monkeypatch.setattr(router, "autenticar", ok)
    async with _app(None, redis) as cliente:
        status = [(await _post(cliente, "login")).status_code for _ in range(151)]
        assert status == [200] * 150 + [429]
        assert (await _post(cliente, "login", headers=B)).status_code == 200


async def test_registro_recusado_por_fila_cheia_nao_gasta_vaga(redis, monkeypatch):
    async def ocupado(*_):
        raise ErroApi(503, "x", "ocupado")

    monkeypatch.setattr(router, "registrar", ocupado)
    async with _app(None, redis) as cliente:
        for _ in range(25):
            assert (await _post(cliente, "registro")).status_code == 503


async def test_erro_que_nao_e_senha_devolve_a_vaga(redis, monkeypatch):
    async def ocupado(*_):
        raise ErroApi(503, "x", "ocupado")

    async with _app(None, redis) as cliente:
        monkeypatch.setattr(router, "autenticar", ocupado)
        for _ in range(35):
            assert (await _post(cliente, "login")).status_code == 503


async def test_registro_para_em_vinte_por_origem_contando_repetidos(cliente):
    assert (await _post(cliente, "registro")).status_code == 201
    for _ in range(19):
        assert (await _post(cliente, "registro")).status_code == 409
    assert (await _post(cliente, "registro", email="nova@example.com")).status_code == 429
    outra = await _post(cliente, "registro", email="nova@example.com", headers=B)
    assert outra.status_code == 201


async def test_redis_fora_nao_tranca_o_login_nem_desliga_o_limite(sessao, caplog):
    fora = Redis.from_url(
        "redis://127.0.0.1:1/0", socket_connect_timeout=0.05, retry=Retry(NoBackoff(), 0)
    )
    async with _app(sessao, fora) as cliente:
        assert (await _post(cliente, "registro")).status_code == 201
        for _ in range(11):
            assert (await _post(cliente, "login")).status_code == 200
        for _ in range(10):
            assert (await _post(cliente, "login", senha="senha errada")).status_code == 401
        assert (await _post(cliente, "login")).status_code == 429
        assert (await _post(cliente, "login", headers=B)).status_code == 200
    assert "contado na memória" in caplog.text
    assert EMAIL not in caplog.text


async def test_chaves_nao_trazem_ip_nem_email(cliente, redis, limites_isolados):
    await _post(cliente, "login")
    chaves = await redis.keys(f"{limites_isolados}:*")
    assert len(chaves) == 2
    assert not any("198.51" in c or "ana" in c or "@" in c for c in chaves)


async def test_fila_de_hash_cheia_recusa_na_hora(monkeypatch):
    solta = threading.Event()
    monkeypatch.setattr(senhas, "_hasher", SimpleNamespace(hash=lambda _: solta.wait(10) and "h"))
    pendentes = [asyncio.create_task(senhas.gerar_hash("x")) for _ in range(22)]
    await asyncio.sleep(0.05)
    pendentes.pop().cancel()  # quem desiste não libera a vaga antes de o hash terminar
    await asyncio.sleep(0)
    try:
        with pytest.raises(ErroApi) as erro:
            await senhas.gerar_hash("x")
        assert (erro.value.status, erro.value.headers) == (503, {"Retry-After": "2"})
    finally:
        solta.set()
    assert await asyncio.gather(*pendentes) == ["h"] * 21
    await asyncio.sleep(0.05)
    assert senhas._em_andamento == 0


async def test_insistir_em_conta_bloqueada_nao_tranca_a_rede(redis, monkeypatch):
    async def autenticar(_, credenciais):
        if credenciais.email == EMAIL:
            raise ErroApi(401, "x", "credenciais_invalidas")
        return Usuario(id=uuid.uuid4(), papel=PapelUsuario.CIDADAO)

    monkeypatch.setattr(router, "autenticar", autenticar)
    async with _app(None, redis) as cliente:
        status = [(await _post(cliente, "login")).status_code for _ in range(170)]
        assert status == [401] * 10 + [429] * 160
        assert (await _post(cliente, "login", email="bia@example.com")).status_code == 200


async def test_erro_de_banco_no_registro_nao_gasta_vaga(redis, monkeypatch):
    async def quebrar(*_):
        raise RuntimeError("banco fora")

    monkeypatch.setattr(router, "registrar", quebrar)
    async with _app(None, redis) as cliente:
        for _ in range(25):
            assert (await _post(cliente, "registro")).status_code == 500
