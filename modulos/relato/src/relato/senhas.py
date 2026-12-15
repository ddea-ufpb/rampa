"""Hash de senha com Argon2id, fora do event loop."""

import asyncio
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerifyMismatchError
from nucleo.erros import ErroApi

# Parâmetros mínimos da OWASP: ~19 MiB por hash cabem no plano free do Render (512 MB).
_hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1, type=Type.ID)
# Duas threads limitam memória e CPU sob rajada de logins; o excedente espera na fila.
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="argon2")
MAX_EM_ESPERA = 20
_em_andamento = 0

# Verificado quando o e-mail não existe, para o tempo de resposta não revelar contas.
_HASH_FICTICIO = _hasher.hash("conta-inexistente")


async def _rodar[T](funcao: Callable[..., T], *args: str) -> T:
    """Roda no executor, ou recusa na hora se a fila já está cheia."""
    global _em_andamento
    if _em_andamento >= MAX_EM_ESPERA + _executor._max_workers:
        raise ErroApi(503, "Muitos acessos agora. Tente de novo.", "ocupado", {"Retry-After": "2"})
    _em_andamento += 1
    tarefa = asyncio.get_running_loop().run_in_executor(_executor, funcao, *args)
    # No fim da tarefa, e não desta corrotina: se o cliente desistir, o hash ainda ocupa a thread.
    tarefa.add_done_callback(_liberar)
    return await asyncio.shield(tarefa)


def _liberar(tarefa: asyncio.Future) -> None:
    global _em_andamento
    _em_andamento -= 1
    if not tarefa.cancelled():
        tarefa.exception()  # marca como lida; quem espera também a recebe


async def gerar_hash(senha: str) -> str:
    return await _rodar(_hasher.hash, senha)


def _confere(senha_hash: str, senha: str) -> bool:
    try:
        return _hasher.verify(senha_hash, senha)
    except VerifyMismatchError:
        # Só senha errada. Falta de memória ou hash corrompido sobe como 500, com log.
        return False


async def verificar(senha: str, senha_hash: str | None) -> bool:
    """`senha_hash=None` (conta inexistente) custa o mesmo que uma senha errada."""
    confere = await _rodar(_confere, senha_hash or _HASH_FICTICIO, senha)
    return confere and senha_hash is not None
