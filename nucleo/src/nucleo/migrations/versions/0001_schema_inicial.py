"""Schema inicial: usuário, relato, moderação, região e view relatos_publicos.

As regras de dados vivem no banco (Fase 1): enums, coordenada válida e diferente de (0,0),
coerência entre origem/autor/anonimato, motivo só em rejeição, confiabilidade em [0,1],
uma decisão por relato e a view pública sem autor e com decaimento (ADR-0004).

Revision ID: 0001_schema_inicial
Revises:
Create Date: 2026-11-30
"""

from alembic import op

revision = "0001_schema_inicial"
down_revision = None
branch_labels = None
depends_on = None

# Meia-vida da confiabilidade, em dias (ADR-0004, REQ-09).
MEIA_VIDA_DIAS = 180

UPGRADE = [
    "CREATE EXTENSION IF NOT EXISTS postgis",
    "CREATE TYPE categoria AS ENUM ('rampa', 'piso_tatil', 'elevador', 'banheiro')",
    "CREATE TYPE status_relato AS ENUM ('pendente', 'aprovado', 'rejeitado')",
    "CREATE TYPE origem_relato AS ENUM ('usuario', 'osm_semente')",
    "CREATE TYPE papel_usuario AS ENUM ('cidadao', 'moderador')",
    """
    CREATE TABLE usuario (
        id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        email       text NOT NULL,
        senha_hash  text NOT NULL,
        papel       papel_usuario NOT NULL DEFAULT 'cidadao',
        criado_em   timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT uq_usuario_email UNIQUE (email),
        CONSTRAINT ck_usuario_email CHECK (email = lower(email) AND position('@' in email) > 1),
        CONSTRAINT ck_usuario_senha_hash CHECK (length(senha_hash) >= 20)
    )
    """,
    """
    CREATE TABLE relato (
        id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        geom                geometry(Point, 4326) NOT NULL,
        categoria           categoria NOT NULL,
        descricao           varchar(500),
        status              status_relato NOT NULL DEFAULT 'pendente',
        origem              origem_relato NOT NULL DEFAULT 'usuario',
        autor_id            uuid REFERENCES usuario (id) ON DELETE RESTRICT,
        anonimo             boolean NOT NULL,
        osm_ref             text,
        data_envio          timestamptz NOT NULL DEFAULT now(),
        confiabilidade      numeric(4, 3),
        ultima_confirmacao  timestamptz,
        motivo_rejeicao     varchar(500),
        CONSTRAINT uq_relato_osm_ref UNIQUE (osm_ref),
        CONSTRAINT ck_relato_nao_zero CHECK (NOT (ST_X(geom) = 0 AND ST_Y(geom) = 0)),
        CONSTRAINT ck_relato_lon CHECK (ST_X(geom) BETWEEN -180 AND 180),
        CONSTRAINT ck_relato_lat CHECK (ST_Y(geom) BETWEEN -90 AND 90),
        CONSTRAINT ck_relato_autoria CHECK (
            (origem = 'osm_semente' AND autor_id IS NULL AND NOT anonimo AND osm_ref IS NOT NULL)
            OR (origem = 'usuario' AND osm_ref IS NULL AND anonimo = (autor_id IS NULL))
        ),
        CONSTRAINT ck_relato_motivo CHECK (motivo_rejeicao IS NULL OR status = 'rejeitado'),
        CONSTRAINT ck_relato_confiabilidade CHECK (confiabilidade BETWEEN 0 AND 1)
    )
    """,
    "CREATE INDEX ix_relato_geom ON relato USING gist (geom)",
    "CREATE INDEX ix_relato_status_data ON relato (status, data_envio)",
    "CREATE INDEX ix_relato_autor ON relato (autor_id)",
    """
    CREATE TABLE moderacao (
        id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        relato_id     uuid NOT NULL REFERENCES relato (id) ON DELETE CASCADE,
        moderador_id  uuid NOT NULL REFERENCES usuario (id) ON DELETE RESTRICT,
        decisao       status_relato NOT NULL,
        motivo        varchar(500),
        decidido_em   timestamptz NOT NULL DEFAULT now(),
        CONSTRAINT uq_moderacao_relato UNIQUE (relato_id),
        CONSTRAINT ck_moderacao_decisao CHECK (decisao <> 'pendente')
    )
    """,
    """
    CREATE TABLE regiao (
        id    text PRIMARY KEY,
        nome  text NOT NULL,
        geom  geometry(MultiPolygon, 4326) NOT NULL
    )
    """,
    "CREATE INDEX ix_regiao_geom ON regiao USING gist (geom)",
    # Contrato C2/C3 (CONTRATOS.md): só aprovados, sem autor, confiabilidade já decaída.
    f"""
    CREATE VIEW relatos_publicos AS
    SELECT
        id,
        geom,
        ST_Y(geom) AS latitude,
        ST_X(geom) AS longitude,
        categoria,
        descricao,
        status,
        origem,
        data_envio,
        ultima_confirmacao,
        round(
            (
                coalesce(confiabilidade, 0)
                * power(
                    0.5,
                    -- greatest(0, ...): data futura (relógio adiantado) não pode inflar acima de 1
                    greatest(
                        0,
                        extract(epoch FROM (now() - coalesce(ultima_confirmacao, data_envio)))
                        / 86400.0 / {MEIA_VIDA_DIAS}
                    )
                )
            )::numeric,
            3
        ) AS confiabilidade
    FROM relato
    WHERE status = 'aprovado'
    """,
]

DOWNGRADE = [
    "DROP VIEW IF EXISTS relatos_publicos",
    "DROP TABLE IF EXISTS regiao",
    "DROP TABLE IF EXISTS moderacao",
    "DROP TABLE IF EXISTS relato",
    "DROP TABLE IF EXISTS usuario",
    "DROP TYPE IF EXISTS papel_usuario",
    "DROP TYPE IF EXISTS origem_relato",
    "DROP TYPE IF EXISTS status_relato",
    "DROP TYPE IF EXISTS categoria",
]


def upgrade() -> None:
    for comando in UPGRADE:
        op.execute(comando)


def downgrade() -> None:
    for comando in DOWNGRADE:
        op.execute(comando)
