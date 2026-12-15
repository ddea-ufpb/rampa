"""Router HTTP do módulo relato: contas (R01), envio (R03) e histórico do usuário (R05)."""

from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends
from nucleo.auth import UsuarioToken, emitir_token, usuario_atual, usuario_opcional
from nucleo.db import get_session
from nucleo.fila import get_redis
from nucleo.modelos import PapelUsuario, Usuario
from nucleo.origem import origem_visitante
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from relato.captcha import get_http
from relato.contas import Credenciais, autenticar, registrar
from relato.envio import NovoRelato, RelatoAceito, enviar_anonimo, enviar_com_login
from relato.historico import MeuRelato, listar
from relato.protecao import limitar_login, limitar_registro

router = APIRouter(prefix="")

Sessao = Annotated[AsyncSession, Depends(get_session)]


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    papel: PapelUsuario


def _token(usuario: Usuario) -> Token:
    return Token(access_token=emitir_token(usuario.id, usuario.papel), papel=usuario.papel)


RedisDep = Annotated[Redis, Depends(get_redis)]
Origem = Annotated[str, Depends(origem_visitante)]


@router.post("/auth/registro", status_code=201, tags=["auth"], operation_id="registrar_usuario")
async def rota_registro(
    credenciais: Credenciais, sessao: Sessao, redis: RedisDep, origem: Origem
) -> Token:
    async with limitar_registro(redis, origem):
        return _token(await registrar(sessao, credenciais))


@router.post("/auth/login", tags=["auth"], operation_id="autenticar_usuario")
async def rota_login(
    credenciais: Credenciais, sessao: Sessao, redis: RedisDep, origem: Origem
) -> Token:
    async with limitar_login(redis, credenciais.email, origem):
        return _token(await autenticar(sessao, credenciais))


@router.post("/relatos", status_code=202, tags=["relato"], operation_id="submit_report")
async def rota_enviar(
    novo: NovoRelato,
    autor: Annotated[UsuarioToken | None, Depends(usuario_opcional)],
    redis: RedisDep,
    origem: Origem,
    http: Annotated[httpx.AsyncClient, Depends(get_http)],
) -> RelatoAceito:
    if autor is None:
        return await enviar_anonimo(redis, http, novo, origem)
    return await enviar_com_login(redis, novo, autor)


@router.get("/relatos/meus", tags=["relato"], operation_id="get_meus_relatos")
async def rota_meus_relatos(
    usuario: Annotated[UsuarioToken, Depends(usuario_atual)], sessao: Sessao
) -> list[MeuRelato]:
    return await listar(sessao, usuario.id)
