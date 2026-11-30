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
| 1 | `relato` | *a definir (Ricardo / José)* | tabela `usuario`, inserção em `relato` (status `pendente`), stream `relatos:ingestao`, contador de rate limit | `POST /auth/registro`, `POST /auth/login`, `POST /relatos`, `GET /relatos/meus` | R01–R05 |
| 2 | `moderacao` | *a definir* | tabela `moderacao`, colunas `status`/`motivo_rejeicao`/`confiabilidade`/`ultima_confirmacao` de `relato`, agrupamento de duplicatas | `GET /moderacao/fila`, `GET /moderacao/relatos/{id}`, `PATCH /moderacao/relatos/{id}` | M01–M02 |
| 3 | `consulta` | *a definir* | carga da semente OSM (`origem = osm_semente`); somente leitura de `relatos_publicos` | `GET /relatos`, `GET /relatos/{id}` | C01–C03 |
| 4 | `mapa` | *a definir* | tabela `regiao`; somente leitura de `relatos_publicos` | `GET /mapa/regioes`, `GET /mapa/exportacao` | visão do gestor |

Cada módulo tem, sozinho: persistência, API, componente concorrente, desempenho medido e testes.

---

## 2. Contratos entre pares

| ID | Produtor → Consumidor | Meio | Formato | Garantias |
|---|---|---|---|---|
| **C1** | relato → moderacao | Stream Redis `relatos:ingestao` | Mensagem JSON: `NovoRelato` (sem `captcha_token`) + `id` (uuid) + `autor_id` (uuid ou `null`) + `anonimo` (bool) + `recebido_em` (ISO 8601) | Entrega pelo menos uma vez; consumidor idempotente por `id`; todo relato persistido entra como `pendente` (REQ-02); 0 perdas em pico de 500 req/s |
| **C2** | moderacao → consulta | View SQL `relatos_publicos` | Colunas do schema `Relato` do openapi.yaml (`id, geom, categoria, descricao, status='aprovado', confiabilidade, origem, data_envio, ultima_confirmacao`) | Só `aprovado` (REQ-04); confiabilidade já decaída na leitura; sem coluna de autor (REQ-11); consulta não escreve |
| **C3** | moderacao → mapa | Mesma view `relatos_publicos` | Igual a C2 | Igual a C2; mapa agrega mas não altera nem recalcula confiabilidade |
| **C4** | api → web | HTTP/JSON | `arquitetura/contratos/openapi.yaml` | Payload fora do schema → 422 (REQ-03); rotas públicas sem autor (REQ-11); erros no schema `Erro` |

---

## 3. Duplo de cada contrato

Os duplos permitem que cada consumidor rode seus testes sem o produtor real.

| Contrato | Duplo | Como usar |
|---|---|---|
| **C1** | **Duplo C1:** fixture `relatos_ingestao.jsonl` (mensagens válidas, duplicadas e com `id` repetido) + produtor fake que publica a fixture num Redis de teste; do lado do relato, consumidor fake em memória que só coleta mensagens | moderacao testa idempotência e persistência sem o módulo relato; relato testa a publicação sem o consumidor real |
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
| `relato` | **Sim** | Publica em Redis de teste e verifica com o consumidor fake (duplo C1); a web usa o duplo C4 |
| `moderacao` | **Sim** | Consome a fixture de mensagens (duplo C1), persiste, aprova/rejeita e calcula confiabilidade; expõe a view `relatos_publicos` verificável por SQL |
| `consulta` | **Sim** | Lê a tabela de fixture (duplo C2) com confiabilidade fixa; testa bbox/raio/categorias e mede p95 com Locust |
| `mapa` | **Sim** | Lê a fixture com regiões (duplo C3); testa agregação e exportação CSV/GeoJSON |

---

*Criado em 2026-11-30 — plano 01-01 (Fase 1 Fundação).*
