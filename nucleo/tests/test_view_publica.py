"""AC-3: a view relatos_publicos só expõe aprovados, sem autor, com decaimento (ADR-0004)."""

import pytest
from sqlalchemy import text

from .apoio import criar_relato, criar_usuario


async def test_view_mostra_so_aprovados(conn):
    await criar_relato(conn, status="pendente")
    aprovado = await criar_relato(conn, status="aprovado", confiabilidade=0.5)
    await criar_relato(conn, status="rejeitado", motivo_rejeicao="duplicado")
    ids = (await conn.execute(text("SELECT id FROM relatos_publicos"))).scalars().all()
    assert ids == [aprovado]


async def test_view_nao_expoe_autor(conn):
    colunas = (
        (
            await conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name = 'relatos_publicos'"
                )
            )
        )
        .scalars()
        .all()
    )
    assert colunas, "view relatos_publicos não encontrada"
    assert not {"autor_id", "anonimo", "email", "senha_hash"} & set(colunas)


async def test_view_nao_vaza_autor_logado(conn):
    autor = await criar_usuario(conn)
    await criar_relato(conn, status="aprovado", anonimo=False, autor_id=autor, confiabilidade=1)
    linha = (await conn.execute(text("SELECT * FROM relatos_publicos"))).mappings().one()
    assert str(autor) not in {str(v) for v in linha.values()}


@pytest.mark.parametrize(
    ("dias", "esperado"),
    [(0, 0.5), (180, 0.25), (360, 0.125)],
)
async def test_decaimento_por_meia_vida(conn, dias, esperado):
    await criar_relato(
        conn,
        status="aprovado",
        confiabilidade=0.5,
        ultima_confirmacao=None,
    )
    await conn.execute(
        text("UPDATE relato SET ultima_confirmacao = now() - make_interval(days => :d)"),
        {"d": dias},
    )
    valor = await conn.scalar(text("SELECT confiabilidade FROM relatos_publicos"))
    assert float(valor) == pytest.approx(esperado, abs=0.001)


async def test_coordenadas_expostas_como_lat_lng(conn):
    await criar_relato(conn, status="aprovado", lon=-34.845, lat=-7.1195, confiabilidade=0.5)
    linha = (await conn.execute(text("SELECT latitude, longitude FROM relatos_publicos"))).one()
    assert linha.latitude == pytest.approx(-7.1195)
    assert linha.longitude == pytest.approx(-34.845)


async def test_confirmacao_no_futuro_nao_passa_de_1(conn):
    await criar_relato(conn, status="aprovado", confiabilidade=0.9)
    await conn.execute(text("UPDATE relato SET ultima_confirmacao = now() + interval '30 days'"))
    valor = await conn.scalar(text("SELECT confiabilidade FROM relatos_publicos"))
    assert float(valor) == pytest.approx(0.9, abs=0.001)
