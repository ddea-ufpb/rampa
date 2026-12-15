"""Normalização das URLs fornecidas pelos painéis do Neon/Upstash (sem banco)."""

import pytest
from nucleo.config import Settings, SettingsAuth, normalizar_database_url
from pydantic import ValidationError


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (
            "postgresql://u:p@ep-x.sa-east-1.aws.neon.tech/rampa?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://u:p@ep-x.sa-east-1.aws.neon.tech/rampa?ssl=require",
        ),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        (
            "postgresql+asyncpg://rampa:rampa@localhost:55432/rampa",
            "postgresql+asyncpg://rampa:rampa@localhost:55432/rampa",
        ),
    ],
)
def test_normalizar_database_url(entrada, esperado):
    assert normalizar_database_url(entrada) == esperado


def test_settings_normaliza_e_preserva_rediss(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h/db?sslmode=require")
    monkeypatch.setenv("REDIS_URL", "rediss://default:tok@x.upstash.io:6379")
    config = Settings(_env_file=None)
    assert config.database_url == "postgresql+asyncpg://u:p@h/db?ssl=require"
    assert config.redis_url == "rediss://default:tok@x.upstash.io:6379"


def test_remove_parametros_libpq_que_o_asyncpg_nao_aceita():
    url = normalizar_database_url(
        "postgresql://u:p@h/db?sslmode=require&options=endpoint%3Dep-x"
        "&application_name=rampa&connect_timeout=10"
    )
    assert url == "postgresql+asyncpg://u:p@h/db?ssl=require&timeout=10"


def test_sem_jwt_secret_nao_configura(monkeypatch):
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(ValidationError, match="jwt_secret"):
        SettingsAuth(_env_file=None)


def test_jwt_secret_curto_e_recusado_sem_vazar_o_valor(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "curto-demais")
    with pytest.raises(ValidationError) as erro:
        SettingsAuth(_env_file=None)
    assert "jwt_secret" in str(erro.value)
    assert "curto-demais" not in str(erro.value)


def test_cors_origens_por_ambiente(monkeypatch):
    monkeypatch.setenv("CORS_ORIGENS", '["https://outra.example"]')
    assert Settings(_env_file=None).cors_origens == ["https://outra.example"]
