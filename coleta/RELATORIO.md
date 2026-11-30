# Relatório da Etapa 2 — Enriquecimento e Entrega (Projeto Rampa)

## 1. Delimitação: Parser Determinístico vs. Modelo Local (Item B1)
* **O que ficou no parser (`coletor.py`):** Extração estruturada do JSON da Overpass API, validação de coordenadas geográficas, arredondamento para 6 casas decimais, limpeza de espaços em branco e geração de hash SHA-256 para idempotência. Nenhuma regra determinística foi delegada ao LLM.
* **O que ficou no agente LLM (`enriquecedor.py`):** Interpretação semântica de combinações de tags do OpenStreetMap (`wheelchair`, `tactile_paving`, `kerb`, `ramp`) associadas ao tipo de estabelecimento e presença ou ausência de nome oficial, classificando o tipo de recurso/barreira e o nível de confiabilidade do registro para moderação no projeto Rampa.

## 2. Configuração do Ambiente e Reprodutibilidade
* **Modelo utilizado:** `qwen3:1.7b` (via Ollama local, tag explícita fixada)
* **Parâmetros de execução:** `temperature: 0`, `MAX_PASSOS = 5`
* **Hardware utilizado:** Ryzen 5 7600X / 16 GB de RAM DDR5 / RX 6600

## 3. Comparação das Medições no Gabarito (40 itens)

| Métrica | Execução 1 (Especificação Pobre) | Execução 2 (Especificação Boa) | Variação |
| :--- | :---: | :---: | :---: |
| **Formato válido (%)** | 100,0% | 100,0% | 0,0% |
| **Acurácia — Categoria (%)** | 27,5% (11/40) | 60,0% (24/40) | **+32,5 p.p.** |
| **Acurácia — Completa (Cat. + Conf.)** | 22,5% (9/40) | 25,0% (10/40) | **+2,5 p.p.** |
| **Tempo total (s)** | 243,47 s | 389,31 s | +145,84 s |
| **Média de passos por item** | 1,00 | 1,77 | +0,77 |
| **Itens não resolvidos** | 0 | 0 | 0 |

### Análise do Ganho de Especificação
Na **Execução 1**, as descrições das ferramentas diziam apenas *o que* cada função fazia e o catálogo (`referencia_v1.json`) não continha critérios de desempate. Como resultado, o modelo ignorou as ferramentas de consulta em 100% dos casos (`1,00` passo/item) e alucinou categorias como `piso_tatil` para polígonos sem nome com `wheelchair: yes`. Na **Execução 2**, ao explicitar **quando** usar `consultar_catalogo` e `buscar_semelhante` e incluir regras de desempate em `referencia_v2.json`, o agente passou a consultar a referência antes de registrar (`1,77` passos/item), eliminando totalmente os falsos positivos de `piso_tatil` e dobrando a acurácia de categoria.

## 4. Matriz de Confusão (Execução 2 — Categoria)

| Esperado \ Predito | `acesso_geral` | `barreira_fisica` | `piso_tatil` | `rampa` | `nao_identificado` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`acesso_geral`** | **20** | 14 | 0 | 0 | 0 |
| **`barreira_fisica`** | 0 | **3** | 0 | 0 | 0 |
| **`piso_tatil`** | 0 | 0 | **1** | 0 | 0 |
| **`rampa`** | 0 | 2 | 0 | **0** | 0 |
| **`nao_identificado`** | 0 | 0 | 0 | 0 | **0** |

## 5. Análise de Erros

### Três Erros Comentados (Execução 2)
1. **`rampa-2026-000045`** — *"Local: Sem nome registrado | Tipo: crossing | Tags: {\"kerb\": \"lowered\"}"*
   * **Esperado:** `rampa` / `media` | **Predito:** `barreira_fisica` / `media`
   * **Análise:** Mesmo consultando o catálogo, o modelo de 1,7B parâmetros interpretou incorretamente o termo técnico em inglês `kerb` (meio-fio) como uma *"elevação do piso"*, ignorando o qualificador `lowered` (rebaixado) que caracteriza justamente o acesso em rampa na travessia.
2. **`rampa-2026-000048`** — *"Local: Vale Verde Supermercado | Tipo: supermarket | Tags: {\"wheelchair\": \"yes\"}"*
   * **Esperado:** `acesso_geral` / `alta` | **Predito:** `barreira_fisica` / `alta`
   * **Análise:** Erro de contradição lógica típico de modelos compactos: na própria justificativa, o agente escreveu que *"com tag 'wheelchair: yes' indica barreira física de acesso"*, invertendo a polaridade da tag afirmativa.
3. **`rampa-2026-000328`** — *"Local: Sem nome registrado | Tipo: yes | Tags: {\"wheelchair\": \"yes\"}"*
   * **Esperado:** `acesso_geral` / `baixa` | **Predito:** `acesso_geral` / `alta`
   * **Análise:** O modelo acertou a categoria (`acesso_geral`), mas desobedeceu à regra de desempate de confiabilidade para polígonos sem nome (`Sem nome registrado`), justificando que a presença da tag `wheelchair=yes` tornaria a ausência de nome irrelevante. Esse comportamento explica por que a acurácia completa ficou em 25,0% apesar dos 60,0% de acerto na categoria.

### Um Erro que Persistiu nas Duas Execuções
* **`rampa-2026-000082`** — *"Local: Mag Shopping | Tipo: mall | Tags: {\"wheelchair\": \"limited\"}"*
  * **Esperado:** `acesso_geral` / `media` | **Predito nas duas execuções:** `barreira_fisica` / `media`
  * **Análise:** Tanto na especificação pobre quanto na boa, o `qwen3:1.7b` associou o valor `limited` à ausência de infraestrutura completa (rampa/piso tátil) e classificou o shopping como `barreira_fisica`, revelando um viés forte do modelo em tratar qualquer restrição parcial (`limited`) como bloqueio físico.

## 6. Decisão de Projeto que Muda Após a Medição (Item C4)
* **Alteração no `CONTRATOS.md` e `openapi-rampa.md`:** A medição mostrou que dados importados do OpenStreetMap apresentam alta incidência de polígonos sem nome (`Sem nome registrado`) e tags genéricas (`wheelchair=limited`), nas quais o modelo local tende a superestimar a confiabilidade (`alta` em vez de `baixa`). Por isso, propõe-se adicionar o campo obrigatório `status_moderacao` (`aprovado` | `pendente_revisao`) no contrato da entidade de pontos de acessibilidade, exigindo validação colaborativa no aplicativo antes de exibir como ponto verificado registros oriundos de importação automática com nome ausente ou tag `limited`.