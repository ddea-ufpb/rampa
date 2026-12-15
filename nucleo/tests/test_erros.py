from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from nucleo.erros import ErroApi, instalar_tratadores
from pydantic import BaseModel, Field


class Corpo(BaseModel):
    senha: str = Field(min_length=8)


app = FastAPI()
instalar_tratadores(app)


@app.post("/corpo")
async def corpo(_: Corpo) -> None: ...


@app.get("/erro-api")
async def erro_api() -> None:
    raise ErroApi(429, "Aguarde.", "limite", {"Retry-After": "30"})


@app.get("/http")
async def http() -> None:
    raise HTTPException(418, "Bule.")


@app.get("/quebra")
async def quebra() -> None:
    raise RuntimeError("detalhe interno")


def _cliente() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_validacao_segue_schema_erro_e_nao_ecoa_o_valor():
    async with _cliente() as cliente:
        resposta = await cliente.post("/corpo", json={"senha": "s3gredo"})
    assert resposta.status_code == 422
    assert set(resposta.json()) == {"detalhe", "codigo"}
    assert "body.senha" in resposta.json()["detalhe"]
    assert "s3gredo" not in resposta.text


async def test_erro_api_preserva_status_e_headers():
    async with _cliente() as cliente:
        resposta = await cliente.get("/erro-api")
    assert resposta.status_code == 429
    assert resposta.headers["retry-after"] == "30"
    assert resposta.json() == {"detalhe": "Aguarde.", "codigo": "limite"}


async def test_http_exception_e_404_seguem_schema_erro():
    async with _cliente() as cliente:
        bule = await cliente.get("/http")
        ausente = await cliente.get("/nao-existe")
    assert bule.json() == {"detalhe": "Bule.", "codigo": "http_418"}
    assert ausente.status_code == 404
    assert set(ausente.json()) == {"detalhe", "codigo"}


async def test_erro_inesperado_e_500_registrado_sem_expor_detalhe(caplog):
    async with _cliente() as cliente:
        resposta = await cliente.get("/quebra")
    assert resposta.status_code == 500
    assert resposta.json()["codigo"] == "erro_interno"
    assert "detalhe interno" not in resposta.text
    assert "detalhe interno" in caplog.text
