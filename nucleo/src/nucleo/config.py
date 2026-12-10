"""Configuração lida do ambiente (ou de um arquivo .env na raiz)."""

from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# O dialeto asyncpg repassa cada parâmetro da query como kwarg de asyncpg.connect(); parâmetros
# libpq desconhecidos (channel_binding, options, application_name...) derrubam a conexão.
# Mantém só o que o asyncpg aceita; traduz os equivalentes da libpq.
_TRADUCAO_LIBPQ = {"sslmode": "ssl", "connect_timeout": "timeout"}
_PARAMS_ASYNCPG = {"ssl", "timeout", "command_timeout", "prepared_statement_cache_size"}


def normalizar_database_url(url: str) -> str:
    """Converte URLs no formato dos painéis (ex.: Neon) para o dialeto asyncpg do SQLAlchemy.

    - `postgres://` / `postgresql://` → `postgresql+asyncpg://`
    - `sslmode` → `ssl`, `connect_timeout` → `timeout`; demais parâmetros libpq são removidos.
    """
    partes = urlsplit(url)
    esquema = partes.scheme
    if esquema in {"postgres", "postgresql"}:
        esquema = "postgresql+asyncpg"
    if esquema != "postgresql+asyncpg":
        return url
    query = []
    for chave, valor in parse_qsl(partes.query, keep_blank_values=True):
        chave = _TRADUCAO_LIBPQ.get(chave, chave)
        if chave in _PARAMS_ASYNCPG:
            query.append((chave, valor))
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
