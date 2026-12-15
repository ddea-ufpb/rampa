"""Contas de usuário: registro, autenticação e promoção a moderador."""

from collections.abc import Callable
from typing import Annotated

from nucleo.erros import ErroApi
from nucleo.modelos import PapelUsuario, Usuario
from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, SecretStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from relato.senhas import gerar_hash, verificar


def _normalizar_email(email: str) -> str:
    # Só ASCII: lower() do Python e do Postgres divergem em alguns caracteres (ck_usuario_email).
    if not email.isascii():
        raise ValueError("use apenas caracteres ASCII no e-mail")
    return email.lower()


def _exigir_utf8(senha: SecretStr) -> SecretStr:
    # JSON aceita surrogate solto ("\\ud800"), que o Argon2 não consegue codificar.
    try:
        senha.get_secret_value().encode()
    except UnicodeEncodeError:
        raise ValueError("caractere inválido") from None
    return senha


Email = Annotated[EmailStr, AfterValidator(_normalizar_email)]
Senha = Annotated[SecretStr, Field(min_length=8, max_length=128), AfterValidator(_exigir_utf8)]


class Credenciais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    senha: Senha


async def registrar(
    sessao: AsyncSession, credenciais: Credenciais, papel: PapelUsuario = PapelUsuario.CIDADAO
) -> Usuario:
    usuario = Usuario(
        email=credenciais.email,
        senha_hash=await gerar_hash(credenciais.senha.get_secret_value()),
        papel=papel,
    )
    sessao.add(usuario)
    try:
        # Sem SELECT prévio: dois registros simultâneos são decididos pela restrição UNIQUE.
        await sessao.commit()
    except IntegrityError as erro:
        await sessao.rollback()
        if "uq_usuario_email" not in str(erro.orig):
            raise
        raise ErroApi(409, "E-mail já cadastrado.", "email_ja_cadastrado") from erro
    return usuario


async def autenticar(sessao: AsyncSession, credenciais: Credenciais) -> Usuario:
    usuario = await sessao.scalar(select(Usuario).where(Usuario.email == credenciais.email))
    # Devolve a conexão ao pool antes do hash, que é a parte lenta.
    await sessao.commit()
    senha_ok = await verificar(
        credenciais.senha.get_secret_value(), usuario.senha_hash if usuario else None
    )
    if usuario is None or not senha_ok:
        raise ErroApi(401, "Credenciais inválidas.", "credenciais_invalidas")
    return usuario


async def criar_ou_promover_moderador(
    sessao: AsyncSession,
    email: str,
    ler_senha_nova: Callable[[], str],
    ler_senha_atual: Callable[[], str],
) -> bool:
    """Cria um moderador ou promove a conta existente. Devolve True se criou.

    O cadastro não confirma e-mail: alguém pode ter registrado antes o endereço do futuro moderador.
    Por isso a promoção exige a senha atual da conta, que só o dono de fato conhece.
    """
    usuario = await sessao.scalar(select(Usuario).where(Usuario.email == email))
    # A digitação da senha pode demorar: não segurar transação aberta enquanto isso.
    await sessao.commit()
    if usuario is None:
        credenciais = Credenciais(email=email, senha=SecretStr(ler_senha_nova()))
        await registrar(sessao, credenciais, PapelUsuario.MODERADOR)
        return True
    if not await verificar(ler_senha_atual(), usuario.senha_hash):
        raise ErroApi(401, "Senha atual não confere; conta não promovida.", "senha_nao_confere")
    usuario.papel = PapelUsuario.MODERADOR
    await sessao.commit()
    return False
