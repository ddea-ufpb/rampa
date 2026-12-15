"""Verificação do Cloudflare Turnstile para envio sem login (REQ-06)."""

import asyncio
import logging
from functools import lru_cache

import httpx
from nucleo.config import get_settings
from nucleo.erros import ErroApi

URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
_TOKEN_RUIM = {"missing-input-response", "invalid-input-response", "timeout-or-duplicate"}
_SEGREDO_RUIM = {"missing-input-secret", "invalid-input-secret"}

# Prazo da verificação inteira; o timeout do httpx vale por etapa (conexão, leitura...).
TIMEOUT_S = 3

logger = logging.getLogger("rampa.relato")


@lru_cache
def get_http() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_S)


def _recusado() -> ErroApi:
    return ErroApi(
        422, "captcha_token: verificação ausente ou inválida. Refaça o captcha.", "captcha_invalido"
    )


def _indisponivel() -> ErroApi:
    return ErroApi(
        503,
        "Envio sem login indisponível no momento. Entre na sua conta ou tente mais tarde.",
        "captcha_indisponivel",
    )


def exigir_token(token: str) -> None:
    if not token:
        raise _recusado()


async def verificar_captcha(http: httpx.AsyncClient, token: str) -> None:
    """Retorna só se a Cloudflare confirmou o token para um dos nossos sites."""
    exigir_token(token)
    ajustes = get_settings()
    segredo = ajustes.turnstile_secret.get_secret_value() if ajustes.turnstile_secret else ""
    if not segredo:
        logger.error("TURNSTILE_SECRET ausente: envio anônimo indisponível")
        raise _indisponivel()
    try:
        async with asyncio.timeout(TIMEOUT_S):
            resposta = await http.post(URL, data={"secret": segredo, "response": token})
        corpo = resposta.json()
        sucesso, erros = corpo.get("success"), set(corpo.get("error-codes") or [])
        hostname = corpo.get("hostname")
    except (httpx.HTTPError, TimeoutError, ValueError, AttributeError, TypeError) as erro:
        logger.error("Turnstile inacessível: %s", type(erro).__name__)
        raise _indisponivel() from erro
    if sucesso is True:
        if hostname in ajustes.turnstile_hostnames:
            return
        logger.warning("captcha resolvido em outro site foi recusado")
        raise _recusado()
    if erros & _SEGREDO_RUIM:
        logger.error("TURNSTILE_SECRET recusado pela Cloudflare: envio anônimo indisponível")
        raise _indisponivel()
    if erros and erros <= _TOKEN_RUIM:
        raise _recusado()
    logger.error("Turnstile não verificou o token: %s", sorted(map(str, erros)))
    raise _indisponivel()
