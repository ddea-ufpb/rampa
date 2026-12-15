"""Origem do visitante: posição medida no Render, sem confiar no que o cliente envia."""

import pytest
from nucleo.origem import _ip, origem_visitante
from starlette.requests import Request


def _req(*xff: str, conexao: str = "10.0.0.9") -> Request:
    headers = [(b"x-forwarded-for", valor.encode()) for valor in xff]
    return Request({"type": "http", "headers": headers, "client": (conexao, 1234)})


def test_usa_o_terceiro_valor_da_direita():
    assert _ip(_req("198.51.100.7, 172.70.0.1, 10.1.1.1")) == "198.51.100.7"


@pytest.mark.parametrize("forjado", ["1.2.3.4", "1.2.3.4, 5.6.7.8, 9.9.9.9", "lixo"])
def test_valor_forjado_nao_muda_a_origem(forjado):
    real = "198.51.100.7, 172.70.0.1, 10.1.1.1"
    assert origem_visitante(_req(f"{forjado}, {real}")) == origem_visitante(_req(real))
    assert origem_visitante(_req(forjado, real)) == origem_visitante(_req(real))


def test_sem_header_usa_a_conexao():
    assert _ip(_req()) == "10.0.0.9"


@pytest.mark.parametrize("cadeia", ["1.2.3.4", "lixo, 172.70.0.1, 10.1.1.1"])
def test_cadeia_inesperada_cai_na_conexao_e_avisa_sem_mostrar_ip(cadeia, caplog):
    assert _ip(_req(cadeia)) == "10.0.0.9"
    assert "X-Forwarded-For" in caplog.text
    assert "1.2.3.4" not in caplog.text


def test_ipv6_do_mesmo_bloco_64_e_a_mesma_origem():
    proxies = ", 172.70.0.1, 10.1.1.1"
    a, b, outro = (
        origem_visitante(_req(ip + proxies))
        for ip in ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", "2001:db8:1:3::1")
    )
    assert a == b != outro
    assert _ip(_req("::ffff:198.51.100.7" + proxies)) == "198.51.100.7"


def test_pseudonimo_nao_traz_o_ip():
    assert "198.51" not in origem_visitante(_req("198.51.100.7, 172.70.0.1, 10.1.1.1"))
