"""Conformidade: toda rota exposta pela app existe no contrato openapi.yaml (fonte de verdade).

O inverso (rota do contrato ainda não implementada) não falha: as fases 2–5 implementam.
"""

from pathlib import Path

import yaml
from rampa_api.main import app

CONTRATO = Path(__file__).resolve().parents[2] / "arquitetura" / "contratos" / "openapi.yaml"
METODOS = {"get", "post", "put", "patch", "delete"}


def _operacoes(paths: dict, prefixo: str = "") -> set[tuple[str, str]]:
    return {
        (metodo.upper(), caminho.removeprefix(prefixo))
        for caminho, operacoes in paths.items()
        for metodo in operacoes
        if metodo in METODOS
    }


def test_app_nao_expoe_rota_fora_do_contrato():
    contrato = yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))
    prefixo = contrato["servers"][0]["url"]
    da_app = _operacoes(app.openapi()["paths"], prefixo)
    do_contrato = _operacoes(contrato["paths"])
    excedentes = sorted(da_app - do_contrato)
    assert not excedentes, f"rotas da app ausentes do openapi.yaml: {excedentes}"


def test_contrato_usa_prefixo_api():
    contrato = yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))
    assert contrato["servers"][0]["url"] == "/api"
