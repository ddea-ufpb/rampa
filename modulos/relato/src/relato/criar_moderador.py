"""CLI: cria um moderador ou promove uma conta existente.

Uso: python -m relato.criar_moderador --email pessoa@example.com
Para promover, é preciso digitar a senha atual da conta. A senha é pedida no terminal, sem eco;
nunca passa por argumento nem pelo histórico do shell.
"""

import argparse
import asyncio
import getpass
import sys

from nucleo.db import get_engine, get_sessionmaker
from nucleo.erros import ErroApi
from pydantic import TypeAdapter, ValidationError

from relato.contas import Email, criar_ou_promover_moderador


def _ler_senha_nova() -> str:
    senha = getpass.getpass("Senha (8 a 128 caracteres): ")
    if getpass.getpass("Repita a senha: ") != senha:
        raise SystemExit("As senhas não conferem.")
    return senha


def _ler_senha_atual() -> str:
    return getpass.getpass("Conta já existe. Senha atual dela: ")


async def _executar(email: str) -> bool:
    try:
        async with get_sessionmaker()() as sessao:
            return await criar_ou_promover_moderador(
                sessao, email, _ler_senha_nova, _ler_senha_atual
            )
    finally:
        await get_engine().dispose()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="relato.criar_moderador", description=__doc__)
    parser.add_argument("--email", required=True)
    argumentos = parser.parse_args(argv)
    try:
        email = TypeAdapter(Email).validate_python(argumentos.email)
        criou = asyncio.run(_executar(email))
    except ValidationError as erro:
        # Só as mensagens: o texto completo do erro inclui o valor digitado.
        sys.exit("; ".join(e["msg"] for e in erro.errors()))
    except ErroApi as erro:
        sys.exit(erro.detalhe)
    print(f"Moderador criado: {email}" if criou else f"Conta promovida a moderador: {email}")


if __name__ == "__main__":
    main()
