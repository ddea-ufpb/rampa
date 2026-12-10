from relato.router import router


def test_router_tem_prefixo_do_contrato():
    assert router.prefix == ""
    assert "relato" in router.tags
