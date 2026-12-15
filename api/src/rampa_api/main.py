"""App FastAPI: monta os routers dos quatro módulos sob /api e expõe /api/saude."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from consulta.router import router as consulta_router
from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mapa.router import router as mapa_router
from moderacao.router import router as moderacao_router
from nucleo.config import get_settings, get_settings_auth
from nucleo.db import get_engine
from nucleo.erros import instalar_tratadores
from nucleo.fila import get_redis
from relato.consumidor import consumidor_ativo
from relato.router import router as relato_router
from sqlalchemy import text


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """O plano free do Render não tem worker: o consumidor da fila roda neste processo."""
    async with consumidor_ativo():
        yield
    await get_redis().aclose()
    await get_engine().dispose()


app = FastAPI(title="API Rampa - Mapa de Acessibilidade", version="1.3.0", lifespan=ciclo_de_vida)
instalar_tratadores(app)
get_settings_auth()  # sem JWT_SECRET válido a API não sobe, em vez de falhar no primeiro login
# Sem credentials: o token vai no header Authorization, não em cookie.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origens,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Retry-After"],
)

api = APIRouter(prefix="/api")

# Cada verificação de dependência responde em até este tempo, ou conta como falha.
TIMEOUT_SAUDE_S = 2.0


async def _checar_db() -> None:
    async with get_engine().connect() as conn:
        await conn.execute(text("SELECT 1"))


async def _checar_redis() -> None:
    # Conexão reaproveitada: PING não conta na cota do Upstash, mas abrir conexão pode contar.
    await get_redis().ping()


def _diagnostico_proxies(request: Request) -> str:
    """Temporário (plano 02-03): em que posição de X-Forwarded-For o Render põe o visitante.

    Só contagens, nunca o IP. `cliente` conta da direita; 0 = nenhuma posição coincide.
    """
    cadeia = [
        valor.strip()
        for linha in request.headers.getlist("x-forwarded-for")
        for valor in linha.split(",")
    ]
    visitante = request.headers.get("cf-connecting-ip")
    posicoes = [i for i, valor in enumerate(reversed(cadeia), start=1) if valor == visitante]
    return f"total={len(cadeia)}; cliente={posicoes[0] if posicoes else 0}"


@api.get("/saude", tags=["infra"], operation_id="get_saude")
async def saude(request: Request) -> JSONResponse:
    headers = {"X-Rampa-Proxies": _diagnostico_proxies(request)}
    estado = {"status": "ok", "db": "ok", "redis": "ok"}
    for nome, checagem in (("db", _checar_db), ("redis", _checar_redis)):
        try:
            await asyncio.wait_for(checagem(), timeout=TIMEOUT_SAUDE_S)
        except Exception:
            estado[nome] = "falha"
    if "falha" in estado.values():
        estado["status"] = "falha"
        return JSONResponse(estado, status_code=503, headers=headers)
    return JSONResponse(estado, headers=headers)


for modulo_router in (relato_router, moderacao_router, consulta_router, mapa_router):
    api.include_router(modulo_router)

app.include_router(api)
