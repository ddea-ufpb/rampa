"""O consumidor acompanha a vida da API, e o Redis fora do ar não impede a subida."""

import asyncio

import pytest
from nucleo.config import Settings, get_settings
from nucleo.fila import get_redis
from rampa_api.main import app


@pytest.fixture
def redis_fora(monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1/0")
    get_settings.cache_clear()
    get_redis.cache_clear()
    assert isinstance(get_settings(), Settings)
    yield
    get_settings.cache_clear()
    get_redis.cache_clear()


def _consumidores() -> list[asyncio.Task]:
    return [t for t in asyncio.all_tasks() if t.get_name() == "consumidor-relatos"]


async def test_consumidor_sobe_e_encerra_com_a_api_mesmo_sem_redis(redis_fora):
    async with app.router.lifespan_context(app):
        await asyncio.sleep(0.2)
        [tarefa] = _consumidores()
        assert not tarefa.done()
    assert _consumidores() == []
