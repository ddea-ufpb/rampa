import os

import pytest
from httpx import ASGITransport, AsyncClient
from rampa_api.main import _diagnostico_proxies, app
from starlette.requests import Request


@pytest.mark.skipif(
    os.environ.get("RAMPA_SKIP_DB") == "1", reason="exige PostGIS e Redis (make up)"
)
async def test_saude_ok():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resposta = await client.get("/api/saude")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "db": "ok", "redis": "ok"}


def test_saude_publicada_no_openapi_da_app():
    assert "/api/saude" in app.openapi()["paths"]


@pytest.mark.parametrize(
    ("headers", "esperado"),
    [
        ([], "total=0; cliente=0"),
        ([("x-forwarded-for", "9.9.9.9, 1.1.1.1, 2.2.2.2")], "total=3; cliente=0"),
        (
            [("x-forwarded-for", "1.1.1.1, 2.2.2.2"), ("cf-connecting-ip", "1.1.1.1")],
            "total=2; cliente=2",
        ),
        (
            [
                ("x-forwarded-for", "1.1.1.1"),
                ("x-forwarded-for", "1.1.1.1,2.2.2.2"),
                ("cf-connecting-ip", "1.1.1.1"),
            ],
            "total=3; cliente=2",
        ),
    ],
)
def test_diagnostico_de_proxies_so_devolve_contagens(headers, esperado):
    crus = [(nome.encode(), valor.encode()) for nome, valor in headers]
    assert _diagnostico_proxies(Request({"type": "http", "headers": crus})) == esperado
