"""AC-6: só o frontend publicado e o de desenvolvimento leem a API pelo navegador."""

import pytest
from httpx import ASGITransport, AsyncClient
from nucleo.db import get_session
from rampa_api.main import app


async def _preflight(origem: str):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        return await cliente.options(
            "/api/auth/login",
            headers={
                "Origin": origem,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )


@pytest.mark.parametrize("origem", ["https://rampa-web-tau.vercel.app", "http://localhost:5173"])
async def test_origem_do_frontend_liberada(origem):
    resposta = await _preflight(origem)
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == origem
    assert "Authorization" in resposta.headers["access-control-allow-headers"]


async def test_outra_origem_nao_e_liberada():
    resposta = await _preflight("https://rampa-web.vercel.app")
    assert "access-control-allow-origin" not in resposta.headers


async def test_erro_500_chega_legivel_ao_frontend(monkeypatch):
    def banco_fora():
        raise ConnectionError("banco fora")

    monkeypatch.setitem(app.dependency_overrides, get_session, banco_fora)
    origem = "http://localhost:5173"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        resposta = await cliente.post(
            "/api/auth/login",
            json={"email": "ana@example.com", "senha": "uma senha"},
            headers={"Origin": origem},
        )
    assert resposta.status_code == 500
    assert resposta.headers["access-control-allow-origin"] == origem
    assert resposta.json()["codigo"] == "erro_interno"


async def test_barra_final_nao_redireciona_para_http():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        resposta = await cliente.post("/api/relatos/", json={})
    assert resposta.status_code == 404
    assert "location" not in resposta.headers
