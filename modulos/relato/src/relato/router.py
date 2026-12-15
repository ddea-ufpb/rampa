"""Router HTTP do módulo relato: contas (R01). Envio de relatos chega no plano 02-02."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from nucleo.auth import emitir_token
from nucleo.db import get_session
from nucleo.modelos import PapelUsuario, Usuario
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from relato.contas import Credenciais, autenticar, registrar

router = APIRouter(prefix="")

Sessao = Annotated[AsyncSession, Depends(get_session)]


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    papel: PapelUsuario


def _token(usuario: Usuario) -> Token:
    return Token(access_token=emitir_token(usuario.id, usuario.papel), papel=usuario.papel)


@router.post("/auth/registro", status_code=201, tags=["auth"], operation_id="registrar_usuario")
async def rota_registro(credenciais: Credenciais, sessao: Sessao) -> Token:
    return _token(await registrar(sessao, credenciais))


@router.post("/auth/login", tags=["auth"], operation_id="autenticar_usuario")
async def rota_login(credenciais: Credenciais, sessao: Sessao) -> Token:
    return _token(await autenticar(sessao, credenciais))
