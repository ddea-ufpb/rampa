"""Consumidor do stream `relatos:ingestao`: grava cada relato aceito como `pendente`.

Entrega pelo menos uma vez + INSERT idempotente por id = cada 202 vira exatamente uma linha.
A mensagem só é confirmada depois do commit; se o processo morrer antes, outra leitura a recupera.
"""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager, suppress

from nucleo.db import get_sessionmaker
from nucleo.fila import criar_redis
from nucleo.modelos import Relato
from pydantic import ValidationError
from redis.asyncio import Redis
from redis.exceptions import ResponseError
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from relato import envio
from relato.envio import CAMPO, MensagemRelato

GRUPO = "gravacao"
# Nome fixo: nomes por processo se acumulariam no grupo a cada reinício do Render.
NOME = "api"
FALHAS = "relatos:falhas"
ESPERA_MAXIMA_S = 30.0

logger = logging.getLogger("rampa.relato")

Mensagem = tuple[str, dict[str, str]]


def _permanente(erro: Exception) -> bool:
    """Repetir não resolve: payload inválido ou dado recusado pelo banco (SQLSTATE 22 e 23)."""
    if isinstance(erro, ValidationError):
        return True
    estado = getattr(getattr(erro, "orig", None), "sqlstate", None) or ""
    return isinstance(erro, DBAPIError) and estado[:2] in {"22", "23"}


def _linha(campos: dict[str, str]) -> dict:
    relato = MensagemRelato.model_validate_json(campos.get(CAMPO, ""))
    return {
        "id": relato.id,
        "geom": f"SRID=4326;POINT({relato.longitude!r} {relato.latitude!r})",
        "categoria": relato.categoria,
        "descricao": relato.descricao or None,
        "autor_id": relato.autor_id,
        "anonimo": relato.anonimo,
        "data_envio": relato.recebido_em,
    }


class Consumidor:
    def __init__(
        self,
        redis: Redis,
        sessoes: async_sessionmaker[AsyncSession],
        *,
        stream: str | None = None,
        falhas: str = FALHAS,
        nome: str = NOME,
        bloqueio_s: float = 30.0,
        ocioso_s: float = 60.0,
        espera_inicial_s: float = 1.0,
        limite_gravacao_s: float = 30.0,
        lote: int = 100,
    ) -> None:
        self.redis = redis
        self.sessoes = sessoes
        self.stream = stream or envio.STREAM
        self.falhas = falhas
        self.nome = nome
        self.bloqueio_s = bloqueio_s
        self.ocioso_s = ocioso_s
        self.espera_inicial_s = espera_inicial_s
        self.limite_gravacao_s = limite_gravacao_s
        self.lote = lote
        self._grupo_pronto = False
        self._proxima_recuperacao = 0.0

    async def executar(self) -> None:
        """Laço até ser cancelado. Nenhum erro o encerra."""
        espera = self.espera_inicial_s
        while True:
            try:
                await self.ciclo()
                espera = self.espera_inicial_s
            except Exception as erro:
                self._grupo_pronto = False
                logger.warning(
                    "consumidor: %s; nova tentativa em %.0f s", type(erro).__name__, espera
                )
                await asyncio.sleep(espera)
                espera = min(espera * 2, ESPERA_MAXIMA_S)

    async def ciclo(self) -> None:
        if not self._grupo_pronto:
            await self._garantir_grupo()
        if time.monotonic() >= self._proxima_recuperacao:
            await self._recuperar_paradas()
            self._proxima_recuperacao = time.monotonic() + self.ocioso_s
        inicio = time.monotonic()
        resposta = await self.redis.xreadgroup(
            GRUPO,
            self.nome,
            {self.stream: ">"},
            count=self.lote,
            block=max(1, int(self.bloqueio_s * 1000)),
        )
        if resposta:
            await self._processar(resposta[0][1])
            return
        # Servidor que ignora BLOCK responde na hora: sem esta pausa, o laço esgotaria a cota
        # mensal de comandos do Upstash.
        await asyncio.sleep(max(0.0, self.bloqueio_s - (time.monotonic() - inicio)))

    async def _garantir_grupo(self) -> None:
        try:
            await self.redis.xgroup_create(self.stream, GRUPO, id="0", mkstream=True)
        except ResponseError as erro:
            if "BUSYGROUP" not in str(erro):
                raise
        self._grupo_pronto = True

    async def _recuperar_paradas(self) -> None:
        """Assume mensagens lidas e não confirmadas (processo que morreu no meio)."""
        cursor = "0-0"
        while True:
            cursor, mensagens, *_ = await self.redis.xautoclaim(
                self.stream,
                GRUPO,
                self.nome,
                min_idle_time=int(self.ocioso_s * 1000),
                start_id=cursor,
                count=self.lote,
            )
            mensagens = [m for m in mensagens if m[1] is not None]
            if mensagens:
                logger.info("consumidor: %d mensagens recuperadas", len(mensagens))
                await self._processar(mensagens)
            if cursor == "0-0":
                return

    async def _processar(self, mensagens: Sequence[Mensagem]) -> None:
        try:
            await self._gravar_com_espera(mensagens)
        except Exception as erro:
            if not _permanente(erro):
                raise
            if len(mensagens) == 1:
                await self._descartar(mensagens[0], erro)
                return
            # Uma defeituosa derruba o lote inteiro: repete item a item para isolar só ela.
            for mensagem in mensagens:
                await self._processar([mensagem])
            return
        async with self.redis.pipeline(transaction=True) as tubo:
            ids = [id_stream for id_stream, _ in mensagens]
            tubo.xack(self.stream, GRUPO, *ids)
            tubo.xdel(self.stream, *ids)
            await tubo.execute()

    async def _gravar_com_espera(self, mensagens: Sequence[Mensagem]) -> None:
        """Erro transitório (banco fora) repete o mesmo lote; erro permanente sobe."""
        # Ordem fixa por id: dois consumidores com lotes sobrepostos não entram em deadlock.
        linhas = sorted((_linha(campos) for _, campos in mensagens), key=lambda x: x["id"])
        espera = self.espera_inicial_s
        while True:
            try:
                # Conexão travada conta como banco fora, em vez de parar a fila para sempre.
                async with asyncio.timeout(self.limite_gravacao_s), self.sessoes.begin() as sessao:
                    await sessao.execute(
                        insert(Relato).values(linhas).on_conflict_do_nothing(index_elements=["id"])
                    )
                return
            except Exception as erro:
                if _permanente(erro):
                    raise
                logger.warning(
                    "consumidor: gravação falhou (%s); %d mensagens aguardam %.0f s",
                    type(erro).__name__,
                    len(linhas),
                    espera,
                )
            await asyncio.sleep(espera)
            espera = min(espera * 2, ESPERA_MAXIMA_S)

    async def _descartar(self, mensagem: Mensagem, erro: Exception) -> None:
        id_stream, campos = mensagem
        # Sem a mensagem do erro: ela traria a descrição e o autor para o log.
        logger.error(
            "consumidor: mensagem %s movida para %s (%s)",
            id_stream,
            self.falhas,
            type(erro).__name__,
        )
        async with self.redis.pipeline(transaction=True) as tubo:
            registro = {**campos, "id_stream": id_stream, "motivo": type(erro).__name__}
            tubo.xadd(self.falhas, registro, maxlen=1000, approximate=True)
            tubo.xack(self.stream, GRUPO, id_stream)
            tubo.xdel(self.stream, id_stream)
            await tubo.execute()


@asynccontextmanager
async def consumidor_ativo() -> AsyncIterator[asyncio.Task]:
    """Mantém um consumidor rodando enquanto o bloco estiver aberto (lifespan da API)."""
    consumidor = Consumidor(redis := criar_redis(timeout_s=40), get_sessionmaker())
    tarefa = asyncio.create_task(consumidor.executar(), name="consumidor-relatos")
    try:
        yield tarefa
    finally:
        tarefa.cancel()
        with suppress(asyncio.CancelledError):
            await tarefa
        await redis.aclose()
