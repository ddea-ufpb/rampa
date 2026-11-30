import os

import pytest
from httpx import ASGITransport, AsyncClient
from rampa_api.main import app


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
