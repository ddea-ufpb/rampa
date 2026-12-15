"""Envio de relato: valida contra o contrato e enfileira no stream (ADR-0003)."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from nucleo.auth import UsuarioToken
from nucleo.erros import ErroApi
from nucleo.modelos import Categoria
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from redis.asyncio import Redis
from redis.exceptions import RedisError

STREAM = "relatos:ingestao"
CAMPO = "dados"
TIMEOUT_ENFILEIRAR_S = 2.5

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
    captcha_token: str = ""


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
    if autor is None:
        # A verificação do captcha chega no plano 02-03; até lá, nenhum token anônimo é aceito.
        raise ErroApi(
            422,
            "captcha_token: envio sem login ainda não está disponível. Entre na sua conta.",
            "captcha_invalido",
        )
    mensagem = MensagemRelato(
        **novo.model_dump(exclude={"captcha_token"}),
        id=uuid.uuid4(),
        autor_id=autor.id,
        anonimo=False,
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
