"""AC-5: criação e promoção de moderador."""

import getpass

import pytest
from nucleo.erros import ErroApi
from nucleo.modelos import PapelUsuario, Usuario
from relato import criar_moderador
from relato.contas import criar_ou_promover_moderador
from relato.senhas import gerar_hash, verificar
from sqlalchemy import select


def nao_deve_pedir() -> str:
    raise AssertionError("pediu a senha errada")


async def test_cria_moderador(sessao):
    assert await criar_ou_promover_moderador(
        sessao, "mod@example.com", lambda: "senha do mod", nao_deve_pedir
    )
    usuario = await sessao.scalar(select(Usuario))
    assert usuario.papel is PapelUsuario.MODERADOR
    assert await verificar("senha do mod", usuario.senha_hash)


async def _conta(sessao, senha: str) -> str:
    senha_hash = await gerar_hash(senha)
    sessao.add(Usuario(email="ana@example.com", senha_hash=senha_hash))
    await sessao.commit()
    return senha_hash


async def test_promove_conta_com_a_senha_atual_sem_troca_la(sessao):
    senha_hash = await _conta(sessao, "senha antiga")
    criou = await criar_ou_promover_moderador(
        sessao, "ana@example.com", nao_deve_pedir, lambda: "senha antiga"
    )
    assert not criou
    usuario = await sessao.scalar(select(Usuario))
    assert usuario.papel is PapelUsuario.MODERADOR
    assert usuario.senha_hash == senha_hash


async def test_nao_promove_conta_registrada_por_outra_pessoa(sessao):
    await _conta(sessao, "senha do invasor")
    with pytest.raises(ErroApi, match="não promovida"):
        await criar_ou_promover_moderador(
            sessao, "ana@example.com", nao_deve_pedir, lambda: "senha da ana"
        )
    assert await sessao.scalar(select(Usuario.papel)) is PapelUsuario.CIDADAO


def test_senhas_diferentes_abortam(monkeypatch):
    respostas = iter(["senha numero 1", "senha numero 2"])
    monkeypatch.setattr(getpass, "getpass", lambda _: next(respostas))
    with pytest.raises(SystemExit, match="não conferem"):
        criar_moderador._ler_senha_nova()


def test_email_invalido_aborta_antes_de_tocar_o_banco():
    with pytest.raises(SystemExit, match="email"):
        criar_moderador.main(["--email", "sem-arroba"])
