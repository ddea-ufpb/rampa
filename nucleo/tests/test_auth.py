"""AC-3: papéis verificados por dependências que qualquer módulo usa."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.auth import (
    UsuarioToken,
    emitir_token,
    exigir_moderador,
    usuario_atual,
    usuario_opcional,
)
from nucleo.config import get_settings_auth
from nucleo.db import get_session
from nucleo.erros import instalar_tratadores
from nucleo.modelos import PapelUsuario, Usuario


@pytest.fixture
async def cliente(sessao):
    app = FastAPI()
    instalar_tratadores(app)

    @app.get("/opcional")
    async def opcional(usuario: Annotated[UsuarioToken | None, Depends(usuario_opcional)]):
        return {"id": str(usuario.id) if usuario else None}

    @app.get("/logado")
    async def logado(usuario: Annotated[UsuarioToken, Depends(usuario_atual)]):
        return {"id": str(usuario.id)}

    @app.get("/moderador", dependencies=[Depends(exigir_moderador)])
    async def moderador():
        return {"ok": True}

    app.dependency_overrides[get_session] = lambda: sessao
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        yield cliente


async def _criar(sessao, papel: PapelUsuario) -> Usuario:
    usuario = Usuario(email=f"{uuid.uuid4().hex}@example.com", senha_hash="x" * 30, papel=papel)
    sessao.add(usuario)
    await sessao.commit()
    return usuario


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _assinar(claims: dict, segredo: str | None = None, algoritmo: str = "HS256") -> str:
    chave = segredo if segredo is not None else get_settings_auth().jwt_secret.get_secret_value()
    return jwt.encode(claims, chave, algorithm=algoritmo)


def _claims(**mudancas) -> dict:
    base = {
        "sub": str(uuid.uuid4()),
        "papel": "moderador",
        "exp": datetime.now(UTC) + timedelta(hours=1),
    }
    base.update(mudancas)
    return {k: v for k, v in base.items() if v is not None}


TOKENS_INVALIDOS = {
    "expirado": lambda: _assinar(_claims(exp=datetime.now(UTC) - timedelta(seconds=5))),
    "outra-chave": lambda: _assinar(_claims(), segredo="outra-chave-com-mais-de-32-caracteres"),
    "sem-assinatura": lambda: _assinar(_claims(), segredo="", algoritmo="none"),
    "sem-exp": lambda: _assinar(_claims(exp=None)),
    "sem-sub": lambda: _assinar(_claims(sub=None)),
    "sub-nao-uuid": lambda: _assinar(_claims(sub="1")),
    "papel-desconhecido": lambda: _assinar(_claims(papel="admin")),
    "lixo": lambda: "nao.e.jwt",
}


@pytest.mark.parametrize("rota", ["/opcional", "/logado", "/moderador"])
@pytest.mark.parametrize("caso", TOKENS_INVALIDOS)
async def test_token_invalido_e_401(cliente, rota, caso):
    resposta = await cliente.get(rota, headers=_bearer(TOKENS_INVALIDOS[caso]()))
    assert resposta.status_code == 401
    assert resposta.headers["www-authenticate"] == "Bearer"
    assert resposta.json()["codigo"] == "nao_autenticado"


async def test_sem_token(cliente):
    assert (await cliente.get("/opcional")).json() == {"id": None}
    assert (await cliente.get("/logado")).status_code == 401
    assert (await cliente.get("/moderador")).status_code == 401


async def test_outro_esquema_de_autorizacao_nao_vira_anonimo(cliente):
    resposta = await cliente.get("/opcional", headers={"Authorization": "Basic abc"})
    assert resposta.status_code == 401


async def test_token_emitido_e_aceito_e_vale_24h(cliente):
    usuario_id = uuid.uuid4()
    token = emitir_token(usuario_id, PapelUsuario.CIDADAO)
    assert (await cliente.get("/logado", headers=_bearer(token))).json() == {"id": str(usuario_id)}
    claims = jwt.decode(token, options={"verify_signature": False})
    assert claims["exp"] - claims["iat"] == 24 * 3600


async def test_cidadao_recebe_403(cliente, sessao):
    usuario = await _criar(sessao, PapelUsuario.CIDADAO)
    # Mesmo que o token diga moderador, vale o banco.
    token = emitir_token(usuario.id, PapelUsuario.MODERADOR)
    resposta = await cliente.get("/moderador", headers=_bearer(token))
    assert resposta.status_code == 403
    assert resposta.json()["codigo"] == "sem_permissao"


async def test_moderador_rebaixado_perde_acesso_com_token_valido(cliente, sessao):
    usuario = await _criar(sessao, PapelUsuario.MODERADOR)
    headers = _bearer(emitir_token(usuario.id, PapelUsuario.MODERADOR))
    assert (await cliente.get("/moderador", headers=headers)).status_code == 200
    usuario.papel = PapelUsuario.CIDADAO
    await sessao.commit()
    assert (await cliente.get("/moderador", headers=headers)).status_code == 403
