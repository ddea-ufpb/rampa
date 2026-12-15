# CONTRATOS.md — Rampa

Módulos, contratos entre pares e o duplo de cada contrato (FI-02).

- **Contrato HTTP (fonte de verdade):** [`arquitetura/contratos/openapi.yaml`](arquitetura/contratos/openapi.yaml)
- **Regra de confiabilidade:** [`arquitetura/adr/ADR-0004.md`](arquitetura/adr/ADR-0004.md)
- **Requisitos:** [`arquitetura/requisitos.md`](arquitetura/requisitos.md) (REQ-01..REQ-11)

> **Somente moderacao escreve confiabilidade.** Consulta e mapa leem o valor publicado e nunca o
> recalculam.

---

## 1. Módulos e donos

| # | Módulo | Responsável | Dono de (escrita) | Endpoints (openapi.yaml) | Telas |
|---|---|---|---|---|---|
| 1 | `relato` | Ricardo | tabela `usuario`, inserção em `relato` (status `pendente`), stream `relatos:ingestao`, contador de rate limit | `POST /auth/registro`, `POST /auth/login`, `POST /relatos`, `GET /relatos/meus` | R01–R05 |
| 2 | `moderacao` | Ricardo | tabela `moderacao`, colunas `status`/`motivo_rejeicao`/`confiabilidade`/`ultima_confirmacao` de `relato`, agrupamento de duplicatas | `GET /moderacao/fila`, `GET /moderacao/relatos/{id}`, `PATCH /moderacao/relatos/{id}` | M01–M02 |
| 3 | `consulta` | José | carga da semente OSM (`origem = osm_semente`); somente leitura de `relatos_publicos` | `GET /relatos`, `GET /relatos/{id}` | C01–C03 |
| 4 | `mapa` | José | tabela `regiao`; somente leitura de `relatos_publicos` | `GET /mapa/regioes`, `GET /mapa/exportacao` | visão do gestor |

Cada módulo tem, sozinho: persistência, API, componente concorrente, desempenho medido e testes.

---

## 2. Contratos entre pares

| ID | Produtor → Consumidor | Meio | Formato | Garantias |
|---|---|---|---|---|
| **C1** | relato → moderacao | Tabela `relato` | Linhas com `status = 'pendente'`: `id`, `geom`, `categoria`, `descricao`, `autor_id`, `anonimo`, `data_envio` | Todo `202` vira exatamente uma linha `pendente` (REQ-02); 0 perdas em pico de 500 req/s; depois de inserir, relato não altera mais a linha |
| **C2** | moderacao → consulta | View SQL `relatos_publicos` | Colunas do schema `Relato` do openapi.yaml (`id, geom, categoria, descricao, status='aprovado', confiabilidade, origem, data_envio, ultima_confirmacao`) | Só `aprovado` (REQ-04); confiabilidade já decaída na leitura; sem coluna de autor (REQ-11); consulta não escreve |
| **C3** | moderacao → mapa | Mesma view `relatos_publicos` | Igual a C2 | Igual a C2; mapa agrega mas não altera nem recalcula confiabilidade |
| **C4** | api → web | HTTP/JSON | `arquitetura/contratos/openapi.yaml` | Payload fora do schema → 422 (REQ-03); rotas públicas sem autor (REQ-11); erros no schema `Erro` |

**Stream `relatos:ingestao` (interno ao módulo relato).** `POST /relatos` enfileira e responde 202; um
consumidor no processo da API grava na tabela `relato`. Entrega pelo menos uma vez, gravação idempotente
por `id`. Única exceção ao "todo 202 vira linha": mensagem que o banco recusa (ex.: autor que não existe
mais, o que a v0.1 não permite, pois não há exclusão de conta) vai para `relatos:falhas` e gera erro no log. Nenhum outro módulo lê o stream
(decisão do grupo, PR #8; antes, C1 era o próprio stream).

---

## 3. Duplo de cada contrato

Os duplos permitem que cada consumidor rode seus testes sem o produtor real.

| Contrato | Duplo | Como usar |
|---|---|---|
| **C1** | **Duplo C1:** linhas `pendente` inseridas por SQL na tabela `relato`, sem passar pela fila. No lado do relato, a fixture `modulos/relato/tests/relatos_ingestao.jsonl` (mensagens válidas, repetidas e defeituosas) | moderacao testa fila, decisão e confiabilidade sem o módulo relato; relato testa a gravação sem a API |
| **C2** | **Duplo C2:** view `relatos_publicos` substituída por tabela de fixture populada a partir de `coleta/corpus.jsonl` convertido (`origem = osm_semente`) + relatos sintéticos, com `confiabilidade` fixa por linha | consulta mede p95 e testa filtros por bbox/raio/categoria sem a moderação |
| **C3** | **Duplo C3:** a mesma fixture do duplo C2, acrescida de polígonos de regiões de João Pessoa | mapa testa agregação e exportação sem a moderação |
| **C4** | **Duplo C4:** mock server gerado de `openapi.yaml` (ex.: Prism `prism mock arquitetura/contratos/openapi.yaml`) | web desenvolve e testa as telas sem a API; a API valida respostas contra o mesmo arquivo |

---

## 4. Regra de confiabilidade (resumo)

Detalhes e alternativas em [ADR-0004](arquitetura/adr/ADR-0004.md).

```
confiabilidade = (1 − 0,5^Σpesos) × 0,5^(dias_desde_ultima_confirmacao / 180)
```

- **Pesos:** relato logado 1,0 · anônimo 0,5 · semente OSM 0,3.
- **Concordância:** relatos aprovados da mesma categoria a até 15 m formam um ponto (duplicata) — REQ-08.
- **Decaimento:** meia-vida de 180 dias desde a última confirmação — REQ-09.
- **Parâmetros:** configuráveis; o cálculo vive apenas em moderacao.

---

## 5. Teste de independência

Pergunta: *"Se os outros três módulos desaparecessem, este módulo ainda roda seus testes usando
apenas os duplos?"*

| Módulo | Resposta | Como |
|---|---|---|
| `relato` | **Sim** | Publica e consome num Redis de teste e confere as linhas `pendente` (C1); a web usa o duplo C4 |
| `moderacao` | **Sim** | Lê linhas `pendente` inseridas por SQL (duplo C1), aprova/rejeita e calcula confiabilidade; expõe a view `relatos_publicos` verificável por SQL |
| `consulta` | **Sim** | Lê a tabela de fixture (duplo C2) com confiabilidade fixa; testa bbox/raio/categorias e mede p95 com Locust |
| `mapa` | **Sim** | Lê a fixture com regiões (duplo C3); testa agregação e exportação CSV/GeoJSON |

---

*Criado em 2026-11-30 — plano 01-01 (Fase 1 Fundação).*
