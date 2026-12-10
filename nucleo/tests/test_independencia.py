"""AC-4: nenhum pacote de módulo importa outro pacote de módulo (CONTRATOS.md §5)."""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
MODULOS = ("relato", "moderacao", "consulta", "mapa")


def _imports(arquivo: Path) -> set[str]:
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    nomes: set[str] = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            nomes.update(alias.name.split(".")[0] for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module and no.level == 0:
            nomes.add(no.module.split(".")[0])
    return nomes


@pytest.mark.parametrize("modulo", MODULOS)
def test_modulo_nao_importa_outro_modulo(modulo):
    fontes = sorted((RAIZ / "modulos" / modulo / "src").rglob("*.py"))
    assert fontes, f"nenhum fonte encontrado para {modulo}"
    proibidos = set(MODULOS) - {modulo}
    violacoes = {
        str(arquivo.relative_to(RAIZ)): sorted(_imports(arquivo) & proibidos)
        for arquivo in fontes
        if _imports(arquivo) & proibidos
    }
    assert not violacoes, f"imports entre módulos: {violacoes}"


def test_demo_ci_vermelho():
    # PR de demonstração: falha de propósito para provar que o CI bloqueia o merge.
    assert 1 == 2, "falha intencional (PR de demonstração, não fazer merge)"
