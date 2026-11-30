from moderacao.router import router


def test_router_tem_prefixo_do_contrato():
    assert router.prefix == "/moderacao"
    assert "moderacao" in router.tags
