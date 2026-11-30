from mapa.router import router


def test_router_tem_prefixo_do_contrato():
    assert router.prefix == "/mapa"
    assert "mapa" in router.tags
