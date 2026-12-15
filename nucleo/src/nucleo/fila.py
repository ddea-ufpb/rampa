"""Cliente Redis compartilhado pelas rotas (fila de ingestão e limites por tempo)."""

from functools import lru_cache

from redis.asyncio import BlockingConnectionPool, Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from nucleo.config import get_settings

MAX_CONEXOES = 50


def criar_redis(timeout_s: float) -> Redis:
    """Sem retry automático: repetir um XADD cujo timeout foi só da resposta duplicaria a mensagem.

    RESP2 fixo, para o formato das respostas de stream não depender da versão do cliente.
    """
    pool = BlockingConnectionPool.from_url(
        get_settings().redis_url,
        # No pico, quem passa do limite espera uma conexão livre; o pool comum falharia na hora.
        max_connections=MAX_CONEXOES,
        timeout=2,
        decode_responses=True,
        protocol=2,
        socket_connect_timeout=2,
        socket_timeout=timeout_s,
        retry=Retry(NoBackoff(), 0),
    )
    return Redis.from_pool(pool)


@lru_cache
def get_redis() -> Redis:
    return criar_redis(timeout_s=2)
