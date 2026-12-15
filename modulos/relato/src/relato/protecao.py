"""Limites de tentativas em login e registro.

Cada tentativa ocupa a vaga antes de conferir a senha, para que rajadas simultâneas não passem do
limite; se não foi senha errada, a vaga é devolvida. Se o Redis não responde, a contagem passa para
a memória do processo: trancar todos seria pior, e seguir sem limite permitiria desligá-lo de
propósito com uma rajada.
"""

import logging
from collections import Counter
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager

from nucleo.erros import ErroApi
from nucleo.limites import (
    Ficha,
    LimitadorIndisponivel,
    Limite,
    consumir,
    consumir_local,
    devolver,
)
from nucleo.origem import pseudonimo
from redis.asyncio import Redis

# Nunca só por e-mail: qualquer um trancaria a conta de outra pessoa.
LOGIN_CONTA = Limite("login-conta", maximo=10, janela_s=900)
LOGIN_ORIGEM = Limite("login-origem", maximo=30, janela_s=900)
# Conta também os logins certos, na memória: repeti-los sem parar gastaria a cota do Redis.
LOGIN_TOTAL = Limite("login-total", maximo=150, janela_s=900)
# O laboratório inteiro da UFPB sai por um IP só.
REGISTRO = Limite("registro", maximo=20, janela_s=3600)
# Bem abaixo da fila de hash (22), para uma origem não a ocupar sozinha e derrubar o login de todos.
MAX_SIMULTANEOS = 6

_simultaneos: Counter[str] = Counter()

logger = logging.getLogger("rampa.relato")


@contextmanager
def _uma_de_poucas(origem: str) -> Iterator[None]:
    if _simultaneos[origem] >= MAX_SIMULTANEOS:
        raise ErroApi(503, "Muitos acessos agora. Tente de novo.", "ocupado", {"Retry-After": "2"})
    _simultaneos[origem] += 1
    try:
        yield
    finally:
        _simultaneos[origem] -= 1
        if not _simultaneos[origem]:
            del _simultaneos[origem]


async def _ocupar(redis: Redis, *limites: tuple[Limite, str]) -> list[Ficha]:
    fichas: list[Ficha] = []
    try:
        for limite, origem in limites:
            try:
                fichas.append(await consumir(redis, limite, origem))
            except LimitadorIndisponivel:
                logger.error("Redis não respondeu: limite de %s contado na memória", limite.nome)
                fichas.append(consumir_local(limite, origem))
    except ErroApi:
        await devolver(redis, *fichas)
        raise
    return fichas


@asynccontextmanager
async def limitar_login(redis: Redis, email: str, origem: str) -> AsyncIterator[None]:
    with _uma_de_poucas(origem):
        total = consumir_local(LOGIN_TOTAL, origem)
        conta = pseudonimo(f"{email}|{origem}")
        try:
            fichas = await _ocupar(redis, (LOGIN_CONTA, conta), (LOGIN_ORIGEM, origem))
        except ErroApi:
            # Recusa não conta: insistir numa conta bloqueada trancaria o resto da rede.
            await devolver(redis, total)
            raise
        try:
            yield
        except ErroApi as erro:
            if erro.codigo != "credenciais_invalidas":
                await devolver(redis, *fichas)
            raise
        except Exception:
            await devolver(redis, *fichas)
            raise
        await devolver(redis, *fichas)


@asynccontextmanager
async def limitar_registro(redis: Redis, origem: str) -> AsyncIterator[None]:
    """E-mail repetido também conta: senão a rota serviria para descobrir quem tem conta."""
    with _uma_de_poucas(origem):
        fichas = await _ocupar(redis, (REGISTRO, origem))
        try:
            yield
        except ErroApi as erro:
            if erro.codigo != "email_ja_cadastrado":
                await devolver(redis, *fichas)
            raise
        except Exception:
            await devolver(redis, *fichas)
            raise
