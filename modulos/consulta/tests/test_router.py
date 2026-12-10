from consulta.router import router


def test_router_tem_prefixo_do_contrato():
    assert router.prefix == ""
    assert "consulta" in router.tags
