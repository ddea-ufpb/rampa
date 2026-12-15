"""AC-3, AC-4, AC-5 e AC-8: gravação sem perda nem duplicata, contra Redis e PostGIS reais."""

import asyncio
import json
import uuid
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

import pytest
from nucleo.modelos import Relato, StatusRelato
from relato.consumidor import GRUPO, Consumidor
from relato.envio import MensagemRelato
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

FIXTURE = Path(__file__).with_name("relatos_ingestao.jsonl")


def _consumidor(redis, sessoes, stream, **opcoes) -> Consumidor:
    opcoes = {"bloqueio_s": 0.05, "ocioso_s": 0.0, "espera_inicial_s": 0.01} | opcoes
    return Consumidor(redis, sessoes, stream=stream, falhas=f"{stream}:falhas", **opcoes)


def _mensagem(**campos) -> dict[str, str]:
    base = {
        "id": uuid.uuid4(),
        "latitude": -7.1,
        "longitude": -34.8,
        "categoria": "rampa",
        "autor_id": None,
        "anonimo": True,
        "recebido_em": datetime.now(UTC),
    }
    return {"dados": MensagemRelato(**(base | campos)).model_dump_json()}


async def _publicar(redis, stream, quantidade) -> None:
    for _ in range(quantidade):
        await redis.xadd(stream, _mensagem())


async def _contar(sessoes) -> int:
    async with sessoes() as sessao:
        return await sessao.scalar(select(func.count()).select_from(Relato))


async def _ate(condicao, limite_s: float = 10) -> None:
    async with asyncio.timeout(limite_s):
        while not await condicao():
            await asyncio.sleep(0.02)


async def _parar(tarefa: asyncio.Task) -> None:
    tarefa.cancel()
    with suppress(asyncio.CancelledError):
        await tarefa


async def test_fixture_grava_validas_uma_vez_e_isola_defeituosas(redis, sessoes, stream, caplog):
    casos = [json.loads(linha) for linha in FIXTURE.read_text(encoding="utf-8").splitlines()]
    for caso in casos:
        await redis.xadd(stream, {"dados": json.dumps(caso["dados"])})
    await redis.xadd(stream, {"outro": "campo"})
    await _consumidor(redis, sessoes, stream).ciclo()

    async with sessoes() as sessao:
        consulta = select(Relato, func.ST_Y(Relato.geom)).order_by(Relato.data_envio)
        linhas = (await sessao.execute(consulta)).all()
    assert {str(r.id) for r, _ in linhas} == {
        c["dados"]["id"] for c in casos if c["caso"] == "valida"
    }
    primeiro, latitude = linhas[0]
    assert primeiro.status is StatusRelato.PENDENTE
    assert primeiro.data_envio == datetime(2026, 12, 15, 12, tzinfo=UTC)
    assert latitude == -7.1195
    assert linhas[1][0].descricao is None

    assert await redis.xlen(stream) == 0
    assert (await redis.xpending(stream, GRUPO))["pending"] == 0
    falhas = [campos for _, campos in await redis.xrange(f"{stream}:falhas")]
    assert [f["motivo"] for f in falhas] == ["ValidationError", "IntegrityError", "ValidationError"]
    assert "segredo do autor" not in caplog.text
    assert "0000000000ff" not in caplog.text


async def test_recupera_mensagens_de_consumidor_morto(redis, sessoes, stream):
    await _publicar(redis, stream, 250)
    morto = _consumidor(redis, sessoes, stream, nome="morto")
    await morto._garantir_grupo()
    # Lê tudo e "morre" sem gravar nem confirmar.
    await redis.xreadgroup(GRUPO, "morto", {stream: ">"}, count=250)
    await _consumidor(redis, sessoes, stream, nome="novo").ciclo()
    assert await _contar(sessoes) == 250
    assert await redis.xlen(stream) == 0


async def test_morte_entre_commit_e_confirmacao_nao_duplica(redis, sessoes, stream):
    await _publicar(redis, stream, 5)
    morto = _consumidor(redis, sessoes, stream, nome="morto")
    await morto._garantir_grupo()
    [(_, mensagens)] = await redis.xreadgroup(GRUPO, "morto", {stream: ">"})
    await morto._gravar_com_espera(mensagens)
    await _consumidor(redis, sessoes, stream, nome="novo").ciclo()
    assert await _contar(sessoes) == 5
    assert await redis.xlen(stream) == 0


async def test_dois_consumidores_com_as_mesmas_mensagens(redis, sessoes, stream):
    mensagens = [_mensagem() for _ in range(300)]
    for mensagem in [*mensagens, *reversed(mensagens)]:
        await redis.xadd(stream, mensagem)
    tarefas = [
        asyncio.create_task(_consumidor(redis, sessoes, stream, nome=n).executar()) for n in "ab"
    ]

    async def vazio():
        return await redis.xlen(stream) == 0

    try:
        await _ate(vazio)
    finally:
        for tarefa in tarefas:
            await _parar(tarefa)
    assert await _contar(sessoes) == 300
    assert await redis.xlen(f"{stream}:falhas") == 0


async def _derruba(_, escrita) -> None:
    escrita.close()


async def _trava(_, escrita) -> None:
    try:
        await asyncio.sleep(60)
    finally:
        escrita.close()


@pytest.mark.parametrize("comportamento", [_derruba, _trava])
async def test_banco_fora_espera_e_grava_quando_volta(redis, sessoes, stream, comportamento):
    servidor = await asyncio.start_server(comportamento, "127.0.0.1", 0)
    porta = servidor.sockets[0].getsockname()[1]
    fora = create_async_engine(f"postgresql+asyncpg://x:x@127.0.0.1:{porta}/x")
    consumidor = _consumidor(redis, async_sessionmaker(fora), stream, limite_gravacao_s=0.5)
    await _publicar(redis, stream, 3)
    tarefa = asyncio.create_task(consumidor.executar())
    try:
        await asyncio.sleep(0.7)
        assert not tarefa.done()
        assert await redis.xlen(stream) == 3
        assert await redis.xlen(f"{stream}:falhas") == 0
        consumidor.sessoes = sessoes

        async def gravou():
            return await _contar(sessoes) == 3

        await _ate(gravou)
    finally:
        await _parar(tarefa)
        await fora.dispose()
        servidor.close()


async def test_stream_apagado_nao_encerra_o_consumidor(redis, sessoes, stream):
    tarefa = asyncio.create_task(_consumidor(redis, sessoes, stream).executar())
    try:
        await asyncio.sleep(0.2)
        await redis.delete(stream)
        await _publicar(redis, stream, 1)

        async def gravou():
            return await _contar(sessoes) == 1

        await _ate(gravou)
    finally:
        await _parar(tarefa)


class _RedisContado:
    """Conta comandos; com `ignora_block`, imita um servidor que responde na hora."""

    def __init__(self, redis, ignora_block: bool) -> None:
        self.redis, self.ignora_block, self.comandos = redis, ignora_block, 0

    def __getattr__(self, nome):
        async def chamar(*args, **kwargs):
            self.comandos += 1
            if nome == "xreadgroup" and self.ignora_block:
                kwargs.pop("block")
            return await getattr(self.redis, nome)(*args, **kwargs)

        return chamar


async def test_ocioso_respeita_a_cota_com_ou_sem_block(redis, sessoes, stream):
    # Escala 1:100 — 0,3 s e 0,6 s no lugar de 30 s e 60 s; 0,6 s equivale a um minuto.
    for ignora_block in (False, True):
        contado = _RedisContado(redis, ignora_block)
        consumidor = _consumidor(contado, sessoes, stream, bloqueio_s=0.3, ocioso_s=0.6)
        await consumidor.ciclo()
        contado.comandos = 0
        tarefa = asyncio.create_task(consumidor.executar())
        await asyncio.sleep(1.8)
        await _parar(tarefa)
        assert contado.comandos / 3 <= 6
        assert contado.comandos > 0
