"""Limite de ações por janela deslizante.

`consumir` conta no Redis, de forma atômica entre processos. `consumir_local` conta na memória deste
processo: serve de reserva quando o Redis não responde e para limites que não valem um comando.
"""

import asyncio
import math
import time
import uuid
from dataclasses import dataclass

from redis.asyncio import Redis
from redis.exceptions import RedisError

from nucleo.erros import ErroApi

TIMEOUT_S = 2.0
# Quem já está bloqueado é recusado sem ir ao Redis: não gasta a cota nem ocupa conexões.
MAX_CACHE_BLOQUEIO_S = 30
MAX_CHAVES_LOCAIS = 10_000

_bloqueios: dict[str, tuple[float, float]] = {}  # chave -> (fim do cache, fim do bloqueio)
_limpezas: set[asyncio.Task] = set()  # referência forte: o asyncio só guarda fraca
_contagens: dict[str, dict[str, float]] = {}  # chave -> {ficha: quando a vaga expira}

# KEYS[1] = conjunto; ARGV = agora, janela, máximo, ficha ("" só consulta).
# Devolve 0 se há vaga (e a ocupa, se houver ficha) ou os ms até a próxima vaga.
_SCRIPT = """
local agora, janela, maximo = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', agora - janela)
if redis.call('ZCARD', KEYS[1]) >= maximo then
  local antiga = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
  return math.max(1, math.floor(tonumber(antiga[2]) + janela - agora))
end
if ARGV[4] ~= '' then
  redis.call('ZADD', KEYS[1], agora, ARGV[4])
  redis.call('PEXPIRE', KEYS[1], janela)
end
return 0
"""


@dataclass(frozen=True)
class Limite:
    nome: str
    maximo: int
    janela_s: int


@dataclass(frozen=True)
class Ficha:
    """Vaga ocupada; `devolver` a libera."""

    chave: str
    membro: str
    local: bool = False


class LimitadorIndisponivel(Exception):
    """Redis fora do ar. Quem chama decide se recusa ou segue sem limite."""


def _chave(limite: Limite, origem: str) -> str:
    return f"limite:{limite.nome}:{origem}"


def _guardar[T](destino: dict[str, T], chave: str, valor: T) -> None:
    """Memória limitada: cheia, descarta a chave mais antiga."""
    destino.pop(chave, None)
    if len(destino) >= MAX_CHAVES_LOCAIS:
        del destino[next(iter(destino))]
    destino[chave] = valor


def _recusa(espera_s: float) -> ErroApi:
    return ErroApi(
        429,
        "Limite de tentativas atingido. Aguarde e tente de novo.",
        "limite_excedido",
        {"Retry-After": str(max(1, math.ceil(espera_s)))},
    )


async def _rodar(redis: Redis, limite: Limite, chave: str, membro: str) -> None:
    inicio = time.monotonic()
    fim_cache, fim_bloqueio = _bloqueios.get(chave, (0.0, 0.0))
    if inicio < fim_cache:
        raise _recusa(fim_bloqueio - inicio)
    agora = int(time.time() * 1000)
    argumentos = (agora, limite.janela_s * 1000, limite.maximo, membro)
    try:
        async with asyncio.timeout(TIMEOUT_S):
            espera_ms = int(await redis.eval(_SCRIPT, 1, chave, *argumentos))
    except (RedisError, OSError, TimeoutError) as erro:
        raise LimitadorIndisponivel from erro
    if espera_ms:
        # Pedidos simultâneos podem chegar ao Redis fora de ordem e passar da janela por alguns ms.
        espera_s = min(espera_ms / 1000, limite.janela_s)
        fim_cache = inicio + min(espera_s, MAX_CACHE_BLOQUEIO_S)
        _guardar(_bloqueios, chave, (fim_cache, inicio + espera_s))
        raise _recusa(espera_s)


async def conferir(redis: Redis, limite: Limite, origem: str) -> None:
    """Lança 429 se não há vaga, sem ocupar nenhuma."""
    await _rodar(redis, limite, _chave(limite, origem), "")


async def consumir(redis: Redis, limite: Limite, origem: str) -> Ficha:
    """Ocupa uma vaga ou lança 429."""
    ficha = Ficha(_chave(limite, origem), uuid.uuid4().hex)
    try:
        await _rodar(redis, limite, ficha.chave, ficha.membro)
    except LimitadorIndisponivel:
        # O Redis pode ter ocupado a vaga e só a resposta se perdeu. Em segundo plano, para não
        # somar outra espera à requisição.
        limpeza = asyncio.create_task(devolver(redis, ficha))
        _limpezas.add(limpeza)
        limpeza.add_done_callback(_limpezas.discard)
        raise
    return ficha


def consumir_local(limite: Limite, origem: str) -> Ficha:
    """Como `consumir`, contando só neste processo."""
    ficha = Ficha(_chave(limite, origem), uuid.uuid4().hex, local=True)
    agora = time.monotonic()
    vagas = {m: fim for m, fim in _contagens.get(ficha.chave, {}).items() if fim > agora}
    if len(vagas) >= limite.maximo:
        raise _recusa(min(vagas.values()) - agora)
    vagas[ficha.membro] = agora + limite.janela_s
    _guardar(_contagens, ficha.chave, vagas)
    return ficha


async def devolver(redis: Redis, *fichas: Ficha) -> None:
    """Libera as vagas. Se o Redis falhar, elas expiram sozinhas."""
    for ficha in fichas:
        _bloqueios.pop(ficha.chave, None)
        if ficha.local:
            _contagens.get(ficha.chave, {}).pop(ficha.membro, None)
    remotas = [ficha for ficha in fichas if not ficha.local]
    try:
        async with asyncio.timeout(TIMEOUT_S):
            for ficha in remotas:
                await redis.zrem(ficha.chave, ficha.membro)
    except (RedisError, OSError, TimeoutError):
        return
    finally:
        # De novo: uma recusa durante o ZREM teria recolocado o bloqueio no cache.
        for ficha in remotas:
            _bloqueios.pop(ficha.chave, None)
