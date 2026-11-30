"""AC-2: o banco recusa dados que violam as regras do Rampa, e aceita os válidos."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from .apoio import criar_relato, criar_usuario

# (id do caso, campos do relato, trecho esperado no erro, precisa de autor logado)
CASOS_INVALIDOS = [
    ("coordenada_zero", {"lon": 0, "lat": 0}, "ck_relato_nao_zero", False),
    ("longitude_fora", {"lon": 181}, "ck_relato_lon", False),
    ("latitude_fora", {"lat": -91}, "ck_relato_lat", False),
    ("categoria_invalida", {"categoria": "escada"}, "categoria", False),
    ("descricao_longa", {"descricao": "x" * 501}, "character varying(500)", False),
    ("logado_sem_autor", {"anonimo": False}, "ck_relato_autoria", False),
    ("anonimo_com_autor", {"anonimo": True}, "ck_relato_autoria", True),
    (
        "semente_com_autor",
        {"origem": "osm_semente", "anonimo": False, "osm_ref": "node/1"},
        "ck_relato_autoria",
        True,
    ),
    (
        "semente_sem_osm_ref",
        {"origem": "osm_semente", "anonimo": False},
        "ck_relato_autoria",
        False,
    ),
    ("usuario_com_osm_ref", {"osm_ref": "node/2"}, "ck_relato_autoria", False),
    (
        "motivo_sem_rejeicao",
        {"status": "aprovado", "motivo_rejeicao": "foto ruim"},
        "ck_relato_motivo",
        False,
    ),
    ("confiabilidade_acima", {"confiabilidade": 1.5}, "ck_relato_confiabilidade", False),
    ("confiabilidade_negativa", {"confiabilidade": -0.1}, "ck_relato_confiabilidade", False),
]


@pytest.mark.parametrize(
    ("campos", "trecho_erro", "com_autor"),
    [pytest.param(c, t, a, id=i) for i, c, t, a in CASOS_INVALIDOS],
)
async def test_banco_recusa_relato_invalido(conn, campos, trecho_erro, com_autor):
    if com_autor:
        campos = {**campos, "autor_id": await criar_usuario(conn)}
    savepoint = await conn.begin_nested()
    with pytest.raises(DBAPIError) as erro:
        await criar_relato(conn, **campos)
    await savepoint.rollback()
    assert trecho_erro in str(erro.value.orig)


async def test_relatos_validos_sao_aceitos(conn):
    autor = await criar_usuario(conn)
    await criar_relato(conn)  # anônimo
    await criar_relato(conn, anonimo=False, autor_id=autor)  # logado
    await criar_relato(conn, origem="osm_semente", anonimo=False, osm_ref="node/99")  # semente
    await criar_relato(conn, status="rejeitado", motivo_rejeicao="local inexistente")
    await criar_relato(conn, status="aprovado", confiabilidade=1)
    total = await conn.scalar(text("SELECT count(*) FROM relato"))
    assert total == 5


async def test_osm_ref_unico(conn):
    await criar_relato(conn, origem="osm_semente", anonimo=False, osm_ref="node/7")
    savepoint = await conn.begin_nested()
    with pytest.raises(DBAPIError) as erro:
        await criar_relato(conn, origem="osm_semente", anonimo=False, osm_ref="node/7")
    await savepoint.rollback()
    assert "uq_relato_osm_ref" in str(erro.value.orig)


async def test_uma_decisao_por_relato(conn):
    moderador = await criar_usuario(conn, papel="moderador")
    relato = await criar_relato(conn)
    inserir = text(
        "INSERT INTO moderacao (relato_id, moderador_id, decisao) "
        "VALUES (:r, :m, CAST(:d AS status_relato))"
    )
    await conn.execute(inserir, {"r": relato, "m": moderador, "d": "aprovado"})
    savepoint = await conn.begin_nested()
    with pytest.raises(DBAPIError) as erro:
        await conn.execute(inserir, {"r": relato, "m": moderador, "d": "rejeitado"})
    await savepoint.rollback()
    assert "uq_moderacao_relato" in str(erro.value.orig)


async def test_decisao_nao_pode_ser_pendente(conn):
    moderador = await criar_usuario(conn, papel="moderador")
    relato = await criar_relato(conn)
    savepoint = await conn.begin_nested()
    with pytest.raises(DBAPIError) as erro:
        await conn.execute(
            text(
                "INSERT INTO moderacao (relato_id, moderador_id, decisao) "
                "VALUES (:r, :m, 'pendente')"
            ),
            {"r": relato, "m": moderador},
        )
    await savepoint.rollback()
    assert "ck_moderacao_decisao" in str(erro.value.orig)


@pytest.mark.parametrize(
    ("email", "trecho_erro"),
    [("Maiusculo@exemplo.org", "ck_usuario_email"), ("sem-arroba", "ck_usuario_email")],
)
async def test_email_normalizado(conn, email, trecho_erro):
    savepoint = await conn.begin_nested()
    with pytest.raises(DBAPIError) as erro:
        await conn.execute(
            text("INSERT INTO usuario (email, senha_hash) VALUES (:e, :h)"),
            {"e": email, "h": "$argon2id$" + "x" * 40},
        )
    await savepoint.rollback()
    assert trecho_erro in str(erro.value.orig)
