from relato.router import router


def test_router_tem_prefixo_do_contrato():
    assert router.prefix == ""
    assert {"/auth/registro", "/auth/login"} <= {rota.path for rota in router.routes}
