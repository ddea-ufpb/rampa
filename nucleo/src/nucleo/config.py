"""Configuração lida do ambiente (ou de um arquivo .env na raiz)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://rampa:rampa@localhost:55432/rampa"
    redis_url: str = "redis://localhost:56379/0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
