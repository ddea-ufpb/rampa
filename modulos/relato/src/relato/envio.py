"""Envio de relato: valida contra o contrato e enfileira no stream (ADR-0003)."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

import httpx
from nucleo.auth import UsuarioToken
from nucleo.erros import ErroApi
from nucleo.limites import (
    LimitadorIndisponivel,
    Limite,
    conferir,
    consumir,
    consumir_local,
    devolver,
)
from nucleo.modelos import Categoria
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from redis.asyncio import Redis
from redis.exceptions import RedisError

from relato.captcha import exigir_token, verificar_captcha

STREAM = "relatos:ingestao"
CAMPO = "dados"
TIMEOUT_ENFILEIRAR_S = 2.5
LIMITE_ANONIMO = Limite("anonimo", maximo=5, janela_s=3600)
# Cada verificação é uma chamada à Cloudflare; captcha recusado não gasta o limite de relatos.
LIMITE_CAPTCHA = Limite("captcha", maximo=30, janela_s=900)
# O cadastro não pede captcha nem confirma e-mail: sem teto, uma conta lotaria a moderação.
# Contado na memória da API, para não somar um comando do Redis por relato.
LIMITE_CONTA = Limite("conta", maximo=60, janela_s=3600)

logger = logging.getLogger("rampa.relato")


def _texto_gravavel(texto: str) -> str:
    # O Postgres não guarda NUL, e surrogate solto não é codificável em UTF-8.
    if "\x00" in texto:
        raise ValueError("caractere inválido")
    try:
        texto.encode()
    except UnicodeEncodeError:
        raise ValueError("caractere inválido") from None
    return texto.strip()


Latitude = Annotated[float, Field(strict=True, ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(strict=True, ge=-180, le=180, allow_inf_nan=False)]
Descricao = Annotated[str, Field(max_length=500), AfterValidator(_texto_gravavel)]


class _Ponto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: Latitude
    longitude: Longitude
    categoria: Categoria
    descricao: Descricao = ""

    @model_validator(mode="after")
    def _recusar_zero(self):
        if self.latitude == 0 and self.longitude == 0:
            raise ValueError("coordenada (0,0) não é um local válido")
        return self


class NovoRelato(_Ponto):
    captcha_token: Annotated[str, Field(max_length=2048), AfterValidator(_texto_gravavel)] = ""


class MensagemRelato(_Ponto):
    """Mensagem do stream. Não leva captcha_token."""

    id: uuid.UUID
    autor_id: uuid.UUID | None
    anonimo: bool
    recebido_em: datetime


class RelatoAceito(BaseModel):
    id: uuid.UUID
    status: Literal["pendente"] = "pendente"


async def enfileirar(redis: Redis, novo: NovoRelato, autor: UsuarioToken | None) -> RelatoAceito:
    mensagem = MensagemRelato(
        **novo.model_dump(exclude={"captcha_token"}),
        id=uuid.uuid4(),
        autor_id=autor.id if autor else None,
        anonimo=autor is None,
        recebido_em=datetime.now(UTC),
    )
    try:
        async with asyncio.timeout(TIMEOUT_ENFILEIRAR_S):
            await redis.xadd(STREAM, {CAMPO: mensagem.model_dump_json()})
    except (RedisError, OSError, TimeoutError) as erro:
        logger.error("fila indisponível ao receber relato: %s", type(erro).__name__)
        raise ErroApi(
            503, "Não foi possível confirmar o relato agora. Tente novamente.", "fila_indisponivel"
        ) from erro
    return RelatoAceito(id=mensagem.id)


async def enviar_com_login(redis: Redis, novo: NovoRelato, autor: UsuarioToken) -> RelatoAceito:
    ficha = consumir_local(LIMITE_CONTA, str(autor.id))
    try:
        return await enfileirar(redis, novo, autor)
    except ErroApi:
        await devolver(redis, ficha)
        raise


async def enviar_anonimo(
    redis: Redis, http: httpx.AsyncClient, novo: NovoRelato, origem: str
) -> RelatoAceito:
    """REQ-06 e REQ-07. Sem Redis ou sem captcha verificável, recusa: nunca aceita no escuro."""
    exigir_token(novo.captcha_token)
    try:
        # Antes do captcha: quem já esgotou o limite não gera chamada à Cloudflare.
        await conferir(redis, LIMITE_ANONIMO, origem)
        await consumir(redis, LIMITE_CAPTCHA, origem)
        await verificar_captcha(http, novo.captcha_token)
        ficha = await consumir(redis, LIMITE_ANONIMO, origem)
    except LimitadorIndisponivel as erro:
        raise ErroApi(
            503, "Não foi possível receber o relato agora. Tente novamente.", "fila_indisponivel"
        ) from erro
    try:
        return await enfileirar(redis, novo, None)
    except ErroApi:
        await devolver(redis, ficha)
        raise
