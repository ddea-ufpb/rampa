"""Limitador por janela deslizante, contra Redis real."""

import asyncio

import pytest
from nucleo.erros import ErroApi
from nucleo.limites import (
    LimitadorIndisponivel,
    Limite,
    conferir,
    consumir,
    consumir_local,
    devolver,
)
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from nucleo import limites

LIMITE = Limite("t", maximo=5, janela_s=3600)


async def test_rajada_simultanea_ocupa_exatamente_o_maximo(redis):
    resultados = await asyncio.gather(
        *(consumir(redis, LIMITE, "a") for _ in range(20)), return_exceptions=True
    )
    recusas = [r for r in resultados if isinstance(r, ErroApi)]
    assert len(recusas) == 15
    assert all(r.status == 429 and 1 <= int(r.headers["Retry-After"]) <= 3600 for r in recusas)
    await consumir(redis, LIMITE, "b")  # outra origem não é afetada


async def test_conferir_nao_ocupa_e_devolver_libera(redis):
    for _ in range(10):
        await conferir(redis, LIMITE, "a")
    fichas = [await consumir(redis, LIMITE, "a") for _ in range(5)]
    with pytest.raises(ErroApi):
        await conferir(redis, LIMITE, "a")
    await devolver(redis, fichas[0])
    await conferir(redis, LIMITE, "a")


async def test_vaga_volta_quando_a_janela_passa_e_a_chave_expira(redis, limites_isolados):
    curto = Limite("curto", maximo=1, janela_s=1)
    await consumir(redis, curto, "a")
    with pytest.raises(ErroApi) as erro:
        await consumir(redis, curto, "a")
    assert erro.value.headers == {"Retry-After": "1"}
    await asyncio.sleep(1.1)
    assert await redis.keys(f"{limites_isolados}:*") == []
    await consumir(redis, curto, "a")


async def test_redis_fora_e_sinalizado():
    fora = Redis.from_url(
        "redis://203.0.113.1:6379/0", socket_connect_timeout=1, retry=Retry(NoBackoff(), 0)
    )
    with pytest.raises(LimitadorIndisponivel):
        await consumir(fora, LIMITE, "a")


async def test_bloqueado_nao_volta_ao_redis_ate_devolverem_a_vaga(redis, monkeypatch):
    fichas = [await consumir(redis, LIMITE, "a") for _ in range(5)]
    with pytest.raises(ErroApi):
        await consumir(redis, LIMITE, "a")
    chamadas = []
    original = redis.eval

    async def contar(*args):
        chamadas.append(args)
        return await original(*args)

    monkeypatch.setattr(redis, "eval", contar)
    for _ in range(50):
        with pytest.raises(ErroApi) as erro:
            await consumir(redis, LIMITE, "a")
    assert chamadas == []
    assert 3590 <= int(erro.value.headers["Retry-After"]) <= 3600
    await devolver(redis, fichas[0])
    await consumir(redis, LIMITE, "a")


async def test_contagem_local_tem_memoria_limitada(redis, monkeypatch):
    monkeypatch.setattr(limites, "MAX_CHAVES_LOCAIS", 3)
    ficha = consumir_local(LIMITE, "a")
    for _ in range(4):
        consumir_local(LIMITE, "a")
    with pytest.raises(ErroApi):
        consumir_local(LIMITE, "a")
    await devolver(redis, ficha)
    consumir_local(LIMITE, "a")
    for i in range(10):
        consumir_local(LIMITE, f"o{i}")
    assert len(limites._contagens) == 3


async def test_resposta_perdida_nao_deixa_vaga_ocupada(redis, limites_isolados, monkeypatch):
    original = redis.eval

    async def perder_resposta(*args):
        await original(*args)
        raise TimeoutError

    with monkeypatch.context() as m:
        m.setattr(redis, "eval", perder_resposta)
        for _ in range(8):
            with pytest.raises(LimitadorIndisponivel):
                await consumir(redis, LIMITE, "a")
    await asyncio.gather(*limites._limpezas)
    assert await redis.zcard(f"{limites_isolados}:t:a") == 0


async def test_recusa_durante_a_devolucao_nao_fica_no_cache(redis, monkeypatch):
    fichas = [await consumir(redis, LIMITE, "a") for _ in range(5)]
    original = redis.zrem

    async def recusar_antes(*args):
        with pytest.raises(ErroApi):
            await consumir(redis, LIMITE, "a")
        return await original(*args)

    monkeypatch.setattr(redis, "zrem", recusar_antes)
    await devolver(redis, fichas[0])
    await consumir(redis, LIMITE, "a")


async def test_retry_after_nunca_passa_da_janela(redis, monkeypatch):
    agora = limites.time.time()
    for _ in range(5):
        await consumir(redis, LIMITE, "a")
    monkeypatch.setattr(limites.time, "time", lambda: agora - 5)
    with pytest.raises(ErroApi) as erro:
        await consumir(redis, LIMITE, "a")
    assert erro.value.headers == {"Retry-After": "3600"}
