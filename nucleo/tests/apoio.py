"""Funções auxiliares para inserir linhas válidas nos testes de schema."""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

# Ponto válido em João Pessoa (PB).
LAT_JP = -7.1195
LON_JP = -34.845


async def criar_usuario(conn: AsyncConnection, papel: str = "cidadao") -> uuid.UUID:
    resultado = await conn.execute(
        text(
            "INSERT INTO usuario (email, senha_hash, papel) "
            "VALUES (:email, :hash, CAST(:papel AS papel_usuario)) RETURNING id"
        ),
        {
            "email": f"{uuid.uuid4().hex[:10]}@exemplo.org",
            "hash": "$argon2id$" + "x" * 40,
            "papel": papel,
        },
    )
    return resultado.scalar_one()


async def criar_relato(conn: AsyncConnection, **campos) -> uuid.UUID:
    """Insere um relato; campos ausentes recebem valores de um relato anônimo válido."""
    valores = {
        "lon": LON_JP,
        "lat": LAT_JP,
        "categoria": "rampa",
        "descricao": None,
        "status": "pendente",
        "origem": "usuario",
        "autor_id": None,
        "anonimo": True,
        "osm_ref": None,
        "confiabilidade": None,
        "ultima_confirmacao": None,
        "motivo_rejeicao": None,
    }
    valores.update(campos)
    resultado = await conn.execute(
        text(
            """
            INSERT INTO relato (geom, categoria, descricao, status, origem, autor_id, anonimo,
                                osm_ref, confiabilidade, ultima_confirmacao, motivo_rejeicao)
            VALUES (ST_SetSRID(ST_MakePoint(:lon, :lat), 4326),
                    CAST(:categoria AS categoria), :descricao,
                    CAST(:status AS status_relato), CAST(:origem AS origem_relato),
                    :autor_id, :anonimo, :osm_ref, :confiabilidade,
                    CAST(:ultima_confirmacao AS timestamptz), :motivo_rejeicao)
            RETURNING id
            """
        ),
        valores,
    )
    return resultado.scalar_one()
