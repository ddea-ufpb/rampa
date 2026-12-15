"""Configuração lida do ambiente (ou de um arquivo .env na raiz)."""

from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, SecretStr, field_validator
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
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str = "postgresql+asyncpg://rampa:rampa@localhost:55432/rampa"
    redis_url: str = "redis://localhost:56379/0"
    # Posição do visitante em X-Forwarded-For, contada da direita. Medida no Render em 2026-12-15:
    # os 2 últimos valores são do Cloudflare e do balanceador; o cliente só forja os da esquerda.
    posicao_visitante: int = Field(default=3, ge=1)
    # Sem segredo, só o envio anônimo fica indisponível.
    turnstile_secret: SecretStr | None = None
    turnstile_hostnames: list[str] = ["rampa-web-tau.vercel.app"]
    # No ambiente, CORS_ORIGENS é uma lista JSON.
    cors_origens: list[str] = ["https://rampa-web-tau.vercel.app", "http://localhost:5173"]

    @field_validator("database_url")
    @classmethod
    def _normalizar(cls, valor: str) -> str:
        return normalizar_database_url(valor)


class SettingsAuth(BaseSettings):
    """Separada de Settings: migrations e CLIs usam o banco, mas não assinam token."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    # Sem default: um segredo conhecido permitiria forjar token.
    jwt_secret: SecretStr = Field(min_length=32)


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_settings_auth() -> SettingsAuth:
    return SettingsAuth()
