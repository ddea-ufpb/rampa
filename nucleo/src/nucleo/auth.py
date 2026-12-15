"""Tokens JWT e dependências de autenticação usadas por qualquer módulo.

Vive no nucleo porque um módulo não importa outro: relato emite o token, moderacao o verifica.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from nucleo.config import get_settings_auth
from nucleo.db import get_session
from nucleo.erros import ErroApi
from nucleo.modelos import PapelUsuario, Usuario

ALGORITMO = "HS256"
VALIDADE = timedelta(hours=24)

_bearer = HTTPBearer(auto_error=False, scheme_name="bearerAuth", bearerFormat="JWT")


@dataclass(frozen=True)
class UsuarioToken:
    id: uuid.UUID
    papel: PapelUsuario


def emitir_token(usuario_id: uuid.UUID, papel: PapelUsuario) -> str:
    agora = datetime.now(UTC)
    claims = {"sub": str(usuario_id), "papel": papel.value, "iat": agora, "exp": agora + VALIDADE}
    return jwt.encode(
        claims, get_settings_auth().jwt_secret.get_secret_value(), algorithm=ALGORITMO
    )


def _nao_autenticado() -> ErroApi:
    return ErroApi(
        401,
        "Token ausente, inválido ou expirado.",
        "nao_autenticado",
        {"WWW-Authenticate": "Bearer"},
    )


def ler_token(token: str) -> UsuarioToken:
    try:
        claims = jwt.decode(
            token,
            get_settings_auth().jwt_secret.get_secret_value(),
            algorithms=[ALGORITMO],
            options={"require": ["exp", "sub"]},
        )
        return UsuarioToken(uuid.UUID(claims["sub"]), PapelUsuario(claims["papel"]))
    except (jwt.InvalidTokenError, KeyError, ValueError) as erro:
        raise _nao_autenticado() from erro


async def usuario_opcional(
    request: Request,
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UsuarioToken | None:
    """None só quando não há header: credencial inválida é 401, nunca vira acesso anônimo."""
    if "authorization" not in request.headers:
        return None
    if credenciais is None:
        raise _nao_autenticado()
    return ler_token(credenciais.credentials)


async def usuario_atual(
    usuario: Annotated[UsuarioToken | None, Depends(usuario_opcional)],
) -> UsuarioToken:
    """Exige token. Confia na assinatura, sem ir ao banco (ingestão de até 500 req/s)."""
    if usuario is None:
        raise _nao_autenticado()
    return usuario


async def exigir_moderador(
    usuario: Annotated[UsuarioToken, Depends(usuario_atual)],
    sessao: Annotated[AsyncSession, Depends(get_session)],
) -> UsuarioToken:
    """Exige papel moderador (REQ-05), conferido no banco: rebaixar alguém vale na hora."""
    papel = await sessao.scalar(select(Usuario.papel).where(Usuario.id == usuario.id))
    if papel is not PapelUsuario.MODERADOR:
        raise ErroApi(403, "Acesso restrito a moderadores.", "sem_permissao")
    return UsuarioToken(usuario.id, papel)
