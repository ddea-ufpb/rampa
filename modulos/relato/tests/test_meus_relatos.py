"""AC-6: cada um vê só os próprios relatos."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.auth import emitir_token
from nucleo.db import get_session
from nucleo.erros import instalar_tratadores
from nucleo.modelos import Categoria, PapelUsuario, Relato, StatusRelato, Usuario
from relato import historico
from relato.router import router

AGORA = datetime(2026, 12, 15, tzinfo=UTC)


@pytest.fixture
async def cliente(sessao):
    app = FastAPI()
    instalar_tratadores(app)
    app.include_router(router)
    app.dependency_overrides[get_session] = lambda: sessao
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        yield cliente


async def _usuario(sessao, email: str) -> Usuario:
    usuario = Usuario(email=email, senha_hash="x" * 30)
    sessao.add(usuario)
    await sessao.flush()
    return usuario


def _relato(autor: Usuario, minutos: int, **campos) -> Relato:
    return Relato(
        geom="SRID=4326;POINT(-34.845 -7.1195)",
        categoria=Categoria.RAMPA,
        autor_id=autor.id,
        anonimo=False,
        data_envio=AGORA + timedelta(minutes=minutos),
        **campos,
    )


def _como(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {emitir_token(usuario.id, PapelUsuario.CIDADAO)}"}


async def test_lista_so_os_proprios_do_mais_novo_para_o_mais_antigo(cliente, sessao):
    ana, bia = await _usuario(sessao, "ana@example.com"), await _usuario(sessao, "b@example.com")
    sessao.add_all(
        [
            _relato(ana, 1),
            _relato(ana, 3, status=StatusRelato.REJEITADO, motivo_rejeicao="Foto de outro lugar"),
            _relato(ana, 2, status=StatusRelato.APROVADO),
            _relato(bia, 4),
        ]
    )
    await sessao.commit()
    resposta = await cliente.get("/relatos/meus", headers=_como(ana))
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert [r["status"] for r in corpo] == ["rejeitado", "aprovado", "pendente"]
    assert corpo[0]["motivo_rejeicao"] == "Foto de outro lugar"
    assert (corpo[0]["latitude"], corpo[0]["longitude"]) == (-7.1195, -34.845)
    assert not {"autor_id", "email"} & set(corpo[0])


async def test_teto_de_itens(cliente, sessao, monkeypatch):
    monkeypatch.setattr(historico, "LIMITE", 2)
    ana = await _usuario(sessao, "ana@example.com")
    sessao.add_all([_relato(ana, m) for m in range(3)])
    await sessao.commit()
    assert len((await cliente.get("/relatos/meus", headers=_como(ana))).json()) == 2


async def test_vazio_e_sem_login(cliente, sessao):
    ana = await _usuario(sessao, "ana@example.com")
    assert (await cliente.get("/relatos/meus", headers=_como(ana))).json() == []
    assert (await cliente.get("/relatos/meus")).status_code == 401
