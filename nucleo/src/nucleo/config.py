"""Configuração lida do ambiente (ou de um arquivo .env na raiz)."""

from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Parâmetros de query que o asyncpg não aceita na URL (vêm prontos do painel do Neon).
_PARAMS_NAO_SUPORTADOS = {"channel_binding"}


def normalizar_database_url(url: str) -> str:
    """Converte URLs no formato dos painéis (ex.: Neon) para o dialeto asyncpg do SQLAlchemy.

    - `postgres://` / `postgresql://` → `postgresql+asyncpg://`
    - `sslmode=<x>` → `ssl=<x>`; `channel_binding` é removido.
    """
    partes = urlsplit(url)
    esquema = partes.scheme
    if esquema in {"postgres", "postgresql"}:
        esquema = "postgresql+asyncpg"
    if esquema != "postgresql+asyncpg":
        return url
    query = []
    for chave, valor in parse_qsl(partes.query, keep_blank_values=True):
        if chave in _PARAMS_NAO_SUPORTADOS:
            continue
        query.append(("ssl" if chave == "sslmode" else chave, valor))
    return urlunsplit((esquema, partes.netloc, partes.path, urlencode(query), partes.fragment))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://rampa:rampa@localhost:55432/rampa"
    redis_url: str = "redis://localhost:56379/0"

    @field_validator("database_url")
    @classmethod
    def _normalizar(cls, valor: str) -> str:
        return normalizar_database_url(valor)


@lru_cache
def get_settings() -> Settings:
    return Settings()
