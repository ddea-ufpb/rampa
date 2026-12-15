"""Engine e sessões SQLAlchemy assíncronas compartilhadas pelos módulos."""

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from nucleo.config import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    # hide_parameters: o texto do erro vai para o log e traria e-mail, hash e id do autor (REQ-11).
    return create_async_engine(
        get_settings().database_url, pool_pre_ping=True, hide_parameters=True
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Dependência FastAPI: uma sessão por requisição."""
    async with get_sessionmaker()() as session:
        yield session
