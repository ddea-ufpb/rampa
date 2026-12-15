"""AC-1, AC-2 e AC-4: registro e login conforme openapi.yaml, só com nucleo + relato."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from nucleo.auth import ler_token
from nucleo.db import get_session
from nucleo.erros import instalar_tratadores
from nucleo.modelos import PapelUsuario, Usuario
from relato.router import router
from sqlalchemy import select

SENHA = "uma senha longa"


@pytest.fixture
async def cliente(sessao):
    app = FastAPI()
    instalar_tratadores(app)
    app.include_router(router)
    app.dependency_overrides[get_session] = lambda: sessao
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as cliente:
        yield cliente


async def _registrar(cliente, email="ana@example.com", senha=SENHA):
    return await cliente.post("/auth/registro", json={"email": email, "senha": senha})


async def _login(cliente, email="ana@example.com", senha=SENHA):
    return await cliente.post("/auth/login", json={"email": email, "senha": senha})


async def test_registro_cria_cidadao_com_hash_argon2id(cliente, sessao):
    resposta = await _registrar(cliente, "Ana@Example.com")
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert set(corpo) == {"access_token", "token_type", "papel"}
    assert (corpo["token_type"], corpo["papel"]) == ("bearer", "cidadao")
    usuario = await sessao.scalar(select(Usuario).where(Usuario.email == "ana@example.com"))
    assert ler_token(corpo["access_token"]).id == usuario.id
    assert usuario.senha_hash.startswith("$argon2id$")
    assert SENHA not in usuario.senha_hash


async def test_email_repetido_e_409_sem_diferenciar_caixa(cliente):
    await _registrar(cliente)
    resposta = await _registrar(cliente, "ANA@EXAMPLE.COM")
    assert resposta.status_code == 409
    assert resposta.json()["codigo"] == "email_ja_cadastrado"
    assert (await _login(cliente)).status_code == 200


async def test_login_ok(cliente, sessao):
    await _registrar(cliente)
    usuario = await sessao.scalar(select(Usuario))
    usuario.papel = PapelUsuario.MODERADOR
    await sessao.commit()
    resposta = await _login(cliente, "ANA@example.com")
    assert resposta.status_code == 200
    assert resposta.json()["papel"] == "moderador"
    assert ler_token(resposta.json()["access_token"]).papel is PapelUsuario.MODERADOR


async def test_senha_errada_e_conta_inexistente_sao_indistinguiveis(cliente):
    await _registrar(cliente)
    errada = await _login(cliente, senha="senha errada")
    inexistente = await _login(cliente, "ninguem@example.com")
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json()


async def test_conta_inexistente_tambem_paga_o_custo_do_hash(cliente, monkeypatch):
    chamadas = []
    import relato.senhas as senhas

    original = senhas._confere
    monkeypatch.setattr(senhas, "_confere", lambda h, s: chamadas.append(h) or original(h, s))
    await _login(cliente, "ninguem@example.com")
    assert len(chamadas) == 1


@pytest.mark.parametrize("rota", ["/auth/registro", "/auth/login"])
@pytest.mark.parametrize(
    "corpo",
    [
        {"email": "ana@example.com", "senha": "curta12"},
        {"email": "ana@example.com", "senha": "x" * 129},
        {"email": "sem-arroba", "senha": SENHA},
        {"email": "joão@example.com", "senha": SENHA},
        {"email": "ana@example.com"},
        {"email": "ana@example.com", "senha": SENHA, "papel": "moderador"},
    ],
)
async def test_fora_do_contrato_e_422_sem_ecoar_senha(cliente, rota, corpo):
    resposta = await cliente.post(rota, json=corpo)
    assert resposta.status_code == 422
    assert set(resposta.json()) == {"detalhe", "codigo"}
    assert corpo.get("senha", SENHA) not in resposta.text


async def test_senha_com_surrogate_invalido_e_422(cliente):
    resposta = await cliente.post(
        "/auth/registro",
        content=b'{"email": "ana@example.com", "senha": "abcdefgh\\ud800"}',
        headers={"Content-Type": "application/json"},
    )
    assert resposta.status_code == 422


async def test_campo_extra_com_surrogate_e_422(cliente):
    resposta = await cliente.post(
        "/auth/login",
        content=b'{"email": "ana@example.com", "senha": "abcdefgh", "\\ud800": 1}',
        headers={"Content-Type": "application/json"},
    )
    assert resposta.status_code == 422


async def test_falha_interna_do_hash_nao_vira_senha_errada(sessao, cliente):
    sessao.add(Usuario(email="ana@example.com", senha_hash="hash-corrompido-no-banco"))
    await sessao.commit()
    assert (await _login(cliente)).status_code == 500
