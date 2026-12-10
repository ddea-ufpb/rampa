"""Modelos SQLAlchemy espelhando a migration 0001.

As restrições (CHECKs, UNIQUEs, enums) são impostas pelo banco na migration; aqui só descrevemos
as colunas para uso dos módulos. A view `relatos_publicos` é o contrato de leitura (C2/C3).
"""

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Categoria(enum.StrEnum):
    RAMPA = "rampa"
    PISO_TATIL = "piso_tatil"
    ELEVADOR = "elevador"
    BANHEIRO = "banheiro"


class StatusRelato(enum.StrEnum):
    PENDENTE = "pendente"
    APROVADO = "aprovado"
    REJEITADO = "rejeitado"


class OrigemRelato(enum.StrEnum):
    USUARIO = "usuario"
    OSM_SEMENTE = "osm_semente"


class PapelUsuario(enum.StrEnum):
    CIDADAO = "cidadao"
    MODERADOR = "moderador"


def _enum(tipo: type[enum.Enum], nome: str) -> Enum:
    return Enum(tipo, name=nome, create_type=False, values_callable=lambda e: [m.value for m in e])


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    email: Mapped[str] = mapped_column(Text, unique=True)
    senha_hash: Mapped[str] = mapped_column(Text)
    papel: Mapped[PapelUsuario] = mapped_column(
        _enum(PapelUsuario, "papel_usuario"), server_default="cidadao"
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Relato(Base):
    __tablename__ = "relato"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    geom: Mapped[WKBElement] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False))
    categoria: Mapped[Categoria] = mapped_column(_enum(Categoria, "categoria"))
    descricao: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[StatusRelato] = mapped_column(
        _enum(StatusRelato, "status_relato"), server_default="pendente"
    )
    origem: Mapped[OrigemRelato] = mapped_column(
        _enum(OrigemRelato, "origem_relato"), server_default="usuario"
    )
    autor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuario.id", ondelete="RESTRICT")
    )
    anonimo: Mapped[bool] = mapped_column(Boolean)
    osm_ref: Mapped[str | None] = mapped_column(Text, unique=True)
    data_envio: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    confiabilidade: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    ultima_confirmacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_rejeicao: Mapped[str | None] = mapped_column(String(500))


class Moderacao(Base):
    __tablename__ = "moderacao"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid()
    )
    relato_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("relato.id", ondelete="CASCADE"), unique=True
    )
    moderador_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuario.id", ondelete="RESTRICT")
    )
    decisao: Mapped[StatusRelato] = mapped_column(_enum(StatusRelato, "status_relato"))
    motivo: Mapped[str | None] = mapped_column(String(500))
    decidido_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Regiao(Base):
    __tablename__ = "regiao"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    nome: Mapped[str] = mapped_column(Text)
    geom: Mapped[WKBElement] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False)
    )
