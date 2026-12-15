"""Histórico do próprio usuário (R05)."""

import uuid
from datetime import datetime

from nucleo.modelos import Categoria, Relato, StatusRelato
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

LIMITE = 200


class MeuRelato(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    latitude: float
    longitude: float
    categoria: Categoria
    descricao: str | None
    status: StatusRelato
    motivo_rejeicao: str | None
    data_envio: datetime


async def listar(sessao: AsyncSession, autor_id: uuid.UUID) -> list[MeuRelato]:
    consulta = (
        select(
            Relato.id,
            func.ST_Y(Relato.geom).label("latitude"),
            func.ST_X(Relato.geom).label("longitude"),
            Relato.categoria,
            Relato.descricao,
            Relato.status,
            Relato.motivo_rejeicao,
            Relato.data_envio,
        )
        .where(Relato.autor_id == autor_id)
        .order_by(Relato.data_envio.desc(), Relato.id)
        .limit(LIMITE)
    )
    return [MeuRelato.model_validate(linha) for linha in await sessao.execute(consulta)]
