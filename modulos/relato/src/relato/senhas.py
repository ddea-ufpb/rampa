"""Hash de senha com Argon2id, fora do event loop."""

import asyncio
from concurrent.futures import ThreadPoolExecutor

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerifyMismatchError

# Parâmetros mínimos da OWASP: ~19 MiB por hash cabem no plano free do Render (512 MB).
_hasher = PasswordHasher(time_cost=2, memory_cost=19_456, parallelism=1, type=Type.ID)
# Duas threads limitam memória e CPU sob rajada de logins; o excedente espera na fila.
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="argon2")

# Verificado quando o e-mail não existe, para o tempo de resposta não revelar contas.
_HASH_FICTICIO = _hasher.hash("conta-inexistente")


async def gerar_hash(senha: str) -> str:
    return await asyncio.get_running_loop().run_in_executor(_executor, _hasher.hash, senha)


def _confere(senha_hash: str, senha: str) -> bool:
    try:
        return _hasher.verify(senha_hash, senha)
    except VerifyMismatchError:
        # Só senha errada. Falta de memória ou hash corrompido sobe como 500, com log.
        return False


async def verificar(senha: str, senha_hash: str | None) -> bool:
    """`senha_hash=None` (conta inexistente) custa o mesmo que uma senha errada."""
    confere = await asyncio.get_running_loop().run_in_executor(
        _executor, _confere, senha_hash or _HASH_FICTICIO, senha
    )
    return confere and senha_hash is not None
