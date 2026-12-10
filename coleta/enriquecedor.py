import argparse
import json
import os
import time
import urllib.request
from collections import Counter

OLLAMA_URL = "http://localhost:11434/api/chat"
MODELO_TAG = "qwen3:1.7b"
MAX_PASSOS = 5

ARQUIVO_CORPUS = "corpus.jsonl"
ARQUIVO_GABARITO = "gabarito.jsonl"
ARQUIVO_DADOS = "dados.jsonl"

CATEGORIAS_VALIDAS = {"rampa", "piso_tatil", "acesso_geral", "barreira_fisica", "nao_identificado"}
CONFIANCAS_VALIDAS = {"alta", "media", "baixa"}

HISTORICO_PROCESSADOS: list[dict] = []


def montar_ferramentas(modo: str) -> list[dict]:
    if modo == "pobre":
        desc_catalogo = "Retorna o catalogo de categorias."
        desc_semelhante = "Busca itens parecidos ja processados."
        desc_registrar = "Salva o resultado."
    else:
        desc_catalogo = (
            "Consulta o catalogo oficial de acessibilidade e regras de desempate em arquivo. "
            "QUANDO USAR: Obrigatoriamente no primeiro passo antes de classificar qualquer item."
        )
        desc_semelhante = (
            "Busca registros ja classificados com o mesmo tipo de local ou tags semelhantes para manter consistencia. "
            "QUANDO USAR: Sempre que o local estiver como 'Sem nome registrado' ou possuir multiplas tags."
        )
        desc_registrar = (
            "Entrega a classificacao final validada e encerra o processamento do item. "
            "QUANDO USAR: Somente apos consultar o catalogo e definir tipo_recurso_ou_barreira e confiabilidade."
        )

    return [
        {
            "type": "function",
            "function": {
                "name": "consultar_catalogo",
                "description": desc_catalogo,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "secao": {
                            "type": "string",
                            "description": "Secao desejada: 'categorias' ou 'confiabilidade'.",
                        }
                    },
                    "required": ["secao"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "buscar_semelhante",
                "description": desc_semelhante,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tipo_local": {
                            "type": "string",
                            "description": "Tipo do local (ex: bus_stop, supermarket, crossing, yes).",
                        }
                    },
                    "required": ["tipo_local"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "registrar",
                "description": desc_registrar,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tipo_recurso_ou_barreira": {
                            "type": "string",
                            "enum": sorted(CATEGORIAS_VALIDAS),
                            "description": "Categoria classificada do recurso ou barreira.",
                        },
                        "confiabilidade": {
                            "type": "string",
                            "enum": sorted(CONFIANCAS_VALIDAS),
                            "description": "Nivel de confiabilidade do registro: alta, media ou baixa.",
                        },
                        "justificativa": {
                            "type": "string",
                            "description": "Breve justificativa baseada nas tags e no nome do local.",
                        },
                    },
                    "required": ["tipo_recurso_ou_barreira", "confiabilidade", "justificativa"],
                },
            },
        },
    ]


def executar_ferramenta(nome: str, args: dict, referencia: dict) -> str:
    if nome == "consultar_catalogo":
        return json.dumps(referencia, ensure_ascii=False)

    if nome == "buscar_semelhante":
        tipo_alvo = str(args.get("tipo_local", "")).strip().lower()
        parecidos = [
            {
                "texto": h["texto"],
                "tipo_recurso_ou_barreira": h["tipo_recurso_ou_barreira"],
                "confiabilidade": h["confiabilidade"],
            }
            for h in HISTORICO_PROCESSADOS
            if h.get("tipo_local") == tipo_alvo
        ][-3:]
        if not parecidos:
            return json.dumps({"mensagem": "Nenhum item semelhante processado ainda."}, ensure_ascii=False)
        return json.dumps(parecidos, ensure_ascii=False)

    return json.dumps({"erro": f"Ferramenta nao permitida: {nome}"}, ensure_ascii=False)


def normalizar_saida_registrar(args: dict) -> tuple[bool, dict]:
    cat = str(args.get("tipo_recurso_ou_barreira", "")).strip().lower()
    conf = str(args.get("confiabilidade", "")).strip().lower()
    just = str(args.get("justificativa", "")).strip()

    if cat not in CATEGORIAS_VALIDAS or conf not in CONFIANCAS_VALIDAS:
        return False, {"erro": f"Valores fora do contrato: categoria='{cat}', confiabilidade='{conf}'"}

    return True, {
        "tipo_recurso_ou_barreira": cat,
        "confiabilidade": conf,
        "justificativa": just or "Classificado pelo agente.",
    }


def chamar_ollama(historico: list[dict], tools: list[dict]) -> dict:
    payload = {
        "model": MODELO_TAG,
        "messages": historico,
        "tools": tools,
        "stream": False,
        "options": {"temperature": 0},
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def processar_item(item: dict, tools: list[dict], referencia: dict) -> dict:
    sistema = (
        "Voce e um agente de classificacao de acessibilidade urbana em Joao Pessoa. "
        "Use as ferramentas disponiveis para consultar as regras e registrar a classificacao final."
    )
    historico = [
        {"role": "system", "content": sistema},
        {"role": "user", "content": f"Classifique este registro:\n{item['texto']}"},
    ]

    passos_usados = 0
    for passo in range(1, MAX_PASSOS + 1):
        passos_usados = passo
        try:
            resposta_api = chamar_ollama(historico, tools)
        except Exception as e:
            return {
                "resolvido": False,
                "formato_valido": False,
                "passos": passos_usados,
                "motivo_nao_resolvido": f"erro_api: {e}",
                "tipo_recurso_ou_barreira": "",
                "confiabilidade": "",
                "justificativa": "",
            }

        msg = resposta_api.get("message", {})
        historico.append(msg)
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:
            historico.append(
                {
                    "role": "user",
                    "content": "Voce nao chamou nenhuma ferramenta. Consulte o catalogo ou chame 'registrar' agora.",
                }
            )
            continue

        for tc in tool_calls:
            fn = tc.get("function", {})
            nome = fn.get("name", "")
            raw_args = fn.get("arguments", {})
            if isinstance(raw_args, str):
                try:
                    args = json.loads(raw_args)
                except json.JSONDecodeError:
                    args = {}
            elif isinstance(raw_args, dict):
                args = raw_args
            else:
                args = {}

            if nome == "registrar":
                ok, resultado = normalizar_saida_registrar(args)
                if ok:
                    HISTORICO_PROCESSADOS.append(
                        {
                            "texto": item["texto"],
                            "tipo_local": item.get("campos", {}).get("tipo_local", ""),
                            **resultado,
                        }
                    )
                    return {
                        "resolvido": True,
                        "formato_valido": True,
                        "passos": passos_usados,
                        "motivo_nao_resolvido": None,
                        **resultado,
                    }
                historico.append({"role": "tool", "content": json.dumps(resultado, ensure_ascii=False)})
            elif nome in {"consultar_catalogo", "buscar_semelhante"}:
                saida = executar_ferramenta(nome, args, referencia)
                historico.append({"role": "tool", "content": saida})
            else:
                historico.append(
                    {
                        "role": "tool",
                        "content": json.dumps({"erro": f"Ferramenta desconhecida: {nome}"}, ensure_ascii=False),
                    }
                )

    return {
        "resolvido": False,
        "formato_valido": False,
        "passos": passos_usados,
        "motivo_nao_resolvido": f"estourou_teto_{MAX_PASSOS}_passos",
        "tipo_recurso_ou_barreira": "",
        "confiabilidade": "",
        "justificativa": "",
    }


def avaliar_gabarito(modo: str, tools: list[dict], referencia: dict) -> dict:
    HISTORICO_PROCESSADOS.clear()
    with open(ARQUIVO_GABARITO, "r", encoding="utf-8") as f:
        itens_gab = [json.loads(linha) for linha in f if linha.strip()]

    inicio = time.perf_counter()
    acertos_cat = 0
    acertos_ambos = 0
    validos = 0
    nao_resolvidos = 0
    total_passos = 0
    matriz = Counter()
    detalhes = []

    for idx, item in enumerate(itens_gab, 1):
        res = processar_item(item, tools, referencia)
        total_passos += res["passos"]
        esperado = item["gabarito"]

        if res["formato_valido"]:
            validos += 1
        if not res["resolvido"]:
            nao_resolvidos += 1

        pred_cat = res["tipo_recurso_ou_barreira"] or "NAO_RESOLVIDO"
        esp_cat = esperado["tipo_recurso_ou_barreira"]
        matriz[f"{esp_cat} -> {pred_cat}"] += 1

        acertou_c = res["tipo_recurso_ou_barreira"] == esp_cat
        acertou_tudo = acertou_c and (res["confiabilidade"] == esperado["confiabilidade"])
        if acertou_c:
            acertos_cat += 1
        if acertou_tudo:
            acertos_ambos += 1

        detalhes.append(
            {
                "id": item["id"],
                "texto": item["texto"],
                "esperado": esperado,
                "predito": {
                    "tipo_recurso_ou_barreira": res["tipo_recurso_ou_barreira"],
                    "confiabilidade": res["confiabilidade"],
                    "justificativa": res["justificativa"],
                },
                "resolvido": res["resolvido"],
                "passos": res["passos"],
                "acertou_categoria": acertou_c,
                "acertou_completo": acertou_tudo,
            }
        )
        print(
            f"[{modo.upper()} {idx:02d}/40] {item['id']} | Esp: {esp_cat}/{esperado['confiabilidade']} "
            f"| Pred: {res['tipo_recurso_ou_barreira']}/{res['confiabilidade']} ({res['passos']}p)"
        )

    tempo_total = round(time.perf_counter() - inicio, 2)
    n = len(itens_gab)
    relatorio = {
        "modo": modo,
        "modelo": MODELO_TAG,
        "temperature": 0,
        "max_passos": MAX_PASSOS,
        "medidas": {
            "formato_valido_pct": round((validos / n) * 100, 1),
            "acuracia_categoria_pct": round((acertos_cat / n) * 100, 1),
            "acuracia_completa_pct": round((acertos_ambos / n) * 100, 1),
            "tempo_total_segundos": tempo_total,
            "media_passos_por_item": round(total_passos / n, 2),
            "itens_nao_resolvidos": nao_resolvidos,
        },
        "matriz_confusao_categoria": dict(matriz),
        "itens": detalhes,
    }

    os.makedirs("medicoes", exist_ok=True)
    caminho_saida = f"medicoes/execucao_{modo}.json"
    with open(caminho_saida, "w", encoding="utf-8") as f_out:
        json.dump(relatorio, f_out, ensure_ascii=False, indent=2)

    print(f"\n=== RESUMO {modo.upper()} ===")
    print(json.dumps(relatorio["medidas"], indent=2, ensure_ascii=False))
    print(f"Salvo em: {caminho_saida}\n")
    return relatorio


def enriquecer_corpus(tools: list[dict], referencia: dict) -> None:
    HISTORICO_PROCESSADOS.clear()
    with open(ARQUIVO_CORPUS, "r", encoding="utf-8") as f:
        corpus = [json.loads(linha) for linha in f if linha.strip()]

    print(f"Enriquecendo todos os {len(corpus)} itens do {ARQUIVO_CORPUS} para gerar {ARQUIVO_DADOS}...")
    with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f_out:
        for idx, item in enumerate(corpus, 1):
            res = processar_item(item, tools, referencia)
            registro_enriquecido = {
                **item,
                "enriquecimento": {
                    "tipo_recurso_ou_barreira": res["tipo_recurso_ou_barreira"],
                    "confiabilidade": res["confiabilidade"],
                    "justificativa": res["justificativa"],
                    "resolvido": res["resolvido"],
                    "motivo_nao_resolvido": res["motivo_nao_resolvido"],
                    "modelo": MODELO_TAG,
                },
            }
            f_out.write(json.dumps(registro_enriquecido, ensure_ascii=False) + "\n")
            if idx % 25 == 0 or idx == len(corpus):
                print(f"[CORPUS] {idx}/{len(corpus)} processados...")

    print(f"Arquivo '{ARQUIVO_DADOS}' concluido com sucesso!")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--modo", choices=["pobre", "boa"], required=True)
    parser.add_argument("--gerar-dados", action="store_true", help="Processa todo o corpus.jsonl para gerar dados.jsonl")
    args = parser.parse_args()

    arq_ref = "referencias/referencia_v1.json" if args.modo == "pobre" else "referencias/referencia_v2.json"
    with open(arq_ref, "r", encoding="utf-8") as f:
        referencia = json.load(f)

    tools = montar_ferramentas(args.modo)
    avaliar_gabarito(args.modo, tools, referencia)

    if args.gerar_dados:
        enriquecer_corpus(tools, referencia)


if __name__ == "__main__":
    main()