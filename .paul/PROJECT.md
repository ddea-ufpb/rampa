---
description: "Pessoas com deficiência e acompanhantes sabem, antes de sair, se o caminho e o destino são utilizáveis — por relatos moderados com confiabilidade que decai no tempo"
type: Project
about: "rampa"
---

# Rampa

## What This Is

Aplicação web responsiva (mobile-first em React) com API FastAPI + PostGIS + Redis, dividida em
quatro módulos independentes — **relato**, **moderação**, **consulta** e **mapa**. Cidadãos relatam
pontos de acessibilidade urbana por categoria; moderadores validam; uma regra de confiabilidade
(concordância + decaimento no tempo) qualifica cada ponto; qualquer pessoa consulta o mapa filtrando
por tipo de necessidade. Projeto da disciplina DINF00071 (CI/UFPB, 2026.2).

## Core Value

Pessoas com deficiência e acompanhantes sabem, antes de sair de casa, se o caminho e o destino são
utilizáveis — por relatos de acessibilidade moderados, com confiabilidade atualizada no tempo.

## Current State

| Attribute | Value |
|-----------|-------|
| Type | Application |
| Version | 0.0.0 |
| Status | Fase 1 completa — fundação publicada; módulos ainda só com scaffold |
| Last Updated | 2026-12-15 |

**Artefatos existentes (entrada para o planejamento):**
- `arquitetura/` — arc42 enxuto: C4 (contexto, contêineres), ADR-0001..0003, REQ-01..05 (EARS), OpenAPI, 5 cenários de qualidade, glossário
- `telas/` — 10 telas (C01–C03, R01–R05, M01–M02), inventário/navegação, diretrizes
- `coleta/` — pipeline OSM/Overpass de João Pessoa (433 itens no corpus, gabarito rotulado) — Trabalho 2, em andamento

## Requirements

### Core Features

- **relato** — login ou envio anônimo (captcha + limite por tempo), seleção do ponto no mapa, categoria, envio → status `pendente` (REQ-02, REQ-03)
- **moderacao** — fila FIFO, aprovar/rejeitar (REQ-05), detecção de duplicata, cálculo de **confiabilidade** (concordância + decaimento por meia-vida)
- **consulta** — busca geoespacial (bbox/raio) e filtro por categoria(s); só aprovados (REQ-04); API pública; p95 < 500ms
- **mapa** — visualização dos pinos com confiabilidade, agregação por região, exportação para o gestor urbano (REQ-01)
- **semente** — dados OSM (`coleta/`) carregados como semente, marcados na interface como "dado externo"

### Validated (Shipped)
- ✓ Contrato único reconciliado (CONTRATOS.md + openapi.yaml) — Phase 1
- ✓ Banco com regras de dados no schema (CHECKs nomeados, view pública com decaimento) — Phase 1
- ✓ CI que falha quando deve (PR #4 bloqueado) e deploy só com CI verde (Render + Vercel) — Phase 1

### Active (In Progress)
- Fase 2 (Relato): login, papéis e CORS (02-01), envio logado com fila e Meus relatos (02-02) anônimo com captcha e limites (02-03) prontos; faltam as telas

### Planned (Next)
- Implementação por módulo: relato e moderação (Ricardo), consulta e mapa (José) — escopo completo, 10 telas
- Entrega: carga, p95, README

### Out of Scope
- Roteamento ponta a ponta / navegação em tempo real — depende de base de calçadas inexistente
- Avaliação técnica de conformidade com norma — relato é experiência de uso, não laudo
- Denúncia formal a órgão público — o sistema informa, não aciona
- Dados médicos/de deficiência do usuário — o sistema não pergunta quem você é
- Fotos do ponto (v0.1) — prazo; prioridade a relato, moderação e mapa
- Exclusão de conta (v0.1) — schema mantém `ON DELETE RESTRICT`
- Confirmação de e-mail no cadastro (v0.1) — prazo
- Refresh token (v0.1) — JWT de 24 h basta
- PWA / service worker e modo offline/cache do C01 (v0.1) — cortados pelo grupo em 2026-12-15

## Target Users

**Primary:** Pessoa com deficiência (cadeira de rodas, mobilidade reduzida, deficiência visual)
- Uso na rua, no celular; precisa saber antes de sair se o caminho/destino é utilizável

**Secondary:**
- Acompanhante/cuidador — planeja trajeto com antecedência
- Gestor urbano — vê barreiras reclamadas por região e prioriza obra (exportação)
- Moderador (interno, desktop) — valida relatos

## Context

**Business Context:** Trabalho acadêmico (DINF00071 — Desenvolvimento Dirigido por Especificação com
Agentes). Ciclo por módulo: Plan → Apply → Unify. Entregas intermediárias a cada seção de implementação.

**Technical Context:** Especificação no padrão arc42 enxuto. Recorte geográfico: João Pessoa (PB).
Fonte externa: OpenStreetMap via Overpass (tags `wheelchair`, `tactile_paving`, `kerb`, `ramp`).

**Divergências conhecidas a resolver no planejamento:**
- M01 usa `GET /api/moderacao/pendentes`; OpenAPI define `/moderacao/fila`
- M01/M02 usam `PATCH /api/relatos/{id}/status`; OpenAPI define `/moderacao/relatos/{id}`
- R04 espera HTTP 202; OpenAPI devolve 201
- C01 usa `bbox`, C03 envia array `categorias`; OpenAPI só aceita uma `categoria`
- Confiabilidade/decaimento e relato anônimo ausentes de REQs e OpenAPI
- `coleta/gabarito.jsonl` tem 39 linhas; script sorteia 40

## Constraints

### Technical Constraints
- Validação estrita do contrato: payload fora do schema → 422 (REQ-03); coordenada (0,0) inválida
- Consulta e mapa **nunca recalculam confiança** — só moderação atribui
- Cada módulo tem, sozinho: persistência, API, componente concorrente, desempenho medido e testes
- Rotas de moderação restritas ao papel moderador (REQ-05)
- Ingestão via fila Redis sem perda de relatos (pico 500 req/s)
- Free tier do Render tem cold start → medição de p95 contra ambiente local/aquecido
- OSM sob ODbL → atribuição obrigatória no mapa

### Business Constraints
- Entrega final: era **2026-12-17**; segundo Ricardo (PR #8), o prazo foi reajustado com o professor. **Nova data a confirmar**; entregas intermediárias por seção
- Equipe: 2 integrantes — **Ricardo**: relato + moderação (fases 2–3); **José**: consulta + mapa (fases 4–5)
- Fase 1 fechou em 2026-12-15 (meta era 03/12); datas das fases 2–6 serão redefinidas com a nova data de entrega
- Infra 100% gratuita

### Compliance Constraints
- Nenhum dado de saúde/deficiência coletado; autor nunca exposto publicamente
- Fotos não podem expor pessoas (armazenamento privado)
- Contagem por região é pública; quem relatou, não
- Interface WCAG 2.2 AA, pt-BR

## Key Decisions

| Decision | Rationale | Date | Status |
|----------|-----------|------|--------|
| FastAPI + Pydantic para a API | Async nativo, validação forte, Swagger automático (ADR-0001) | 2026-11 | Active |
| PostgreSQL + PostGIS, `Geometry(Point)` | Índice espacial, `ST_DWithin` (ADR-0002) | 2026-11 | Active |
| Redis como buffer de ingestão/fila | Concorrência sem perda (ADR-0003) | 2026-11 | Active |
| Frontend React + react-leaflet (tiles OSM) | Escolha do grupo; Leaflet sem chave de API | 2026-11-30 | Active |
| Confiabilidade = score 0–1 (concordância) × decaimento por meia-vida | Mapa não pode envelhecer e mentir | 2026-11-30 | Active |
| Relato com login tem peso maior; anônimo permitido com captcha (Turnstile) + rate limit (Redis) | Abertura sem abrir para spam | 2026-11-30 | Active |
| Dados OSM como semente marcada "dado externo" | Massa crítica antes de usuários reais | 2026-11-30 | Active |
| Deploy: Vercel (web) + Render (API + consumidor) + Neon (PostGIS) + Upstash (Redis); só com CI verde | Gratuito, deploy automático via GitHub | 2026-11-30 | Active |
| Init PAUL na raiz (projeto todo) | Coordenar os 4 módulos em um roadmap | 2026-11-30 | Active |
| Código por módulo em `modulos/<nome>/` (uv workspace) | Independência visível na árvore | 2026-11-30 | Active |
| Vercel via CLI no GitHub Actions (não import direto) | Hobby não importa repositório de organização | 2026-12-10 | Active |
| `main` protegida: PR + checks `lint`, `test`, `contrato`, `web-build`; revisão do outro integrante com bypass de admin | Pedido do grupo (A1.3, A5.9) | 2026-12-10 | Active |
| Migrations no entrypoint do container antes do uvicorn | Render free sem pre-deploy command | 2026-12-10 | Active |
| Neon `sa-east-1`; Render/Upstash na região mais próxima; domínios padrão | Latência e custo zero | 2026-12-10 | Active |
| Auth: sem confirmação de e-mail; JWT 24 h sem refresh; 1º moderador via `make criar-moderador`; moderadores da demo: Ricardo e José | Prazo | 2026-12-10 | Active |
| Turnstile (conta Cloudflare do Ricardo); limite anônimo 5/h por IP via `X-Forwarded-For` | Confirmado pelo grupo | 2026-12-10 | Active |
| Categorias `acesso_geral` e `barreira_fisica` entram no contrato e no schema (Fase 4) | 281+146 dos 433 pontos OSM são acesso geral/barreira | 2026-12-10 | Active |
| Semente: categoria derivada das **tags OSM por regra fixa**; rótulo LLM só como sinal auxiliar | Rótulos LLM contradizem tags (55 `wheelchair=yes`→barreira; 11 meio-fio rebaixado→barreira) | 2026-12-10 | Proposed |
| Regiões: bairros de JP (OSM `admin_level=10` ou IBGE/PMJP) em GeoJSON versionado | Sem dependência externa em runtime | 2026-12-10 | Active |
| Exportação CSV + GeoJSON; p95 medido localmente; sem meta de cobertura | Confirmado pelo grupo | 2026-12-10 | Active |
| Merges na `main` só pelo Ricardo | Vercel Hobby bloqueia deploy de commit de autor fora do time (`TEAM_ACCESS_REQUIRED`) | 2026-12-10 | Active |
| Render usa conexão direta do Neon (sem pooler) | asyncpg + pooler em modo transação exige desligar statement cache | 2026-12-10 | Active |
| Migrations expand/contract; mudanças de API aditivas até a Fase 6 | Hook do Render só enfileira; Vercel pode publicar antes da API | 2026-12-10 | Active |
| Escopo completo: 10 telas (R01–R05, M01–M02, C01–C03); R05 e M02 mantidas. Corta só PWA e offline/cache do C01 | Prazo reajustado (resposta do Ricardo) | 2026-12-15 | Active (José a confirmar em consulta/mapa) |
| Consumidor da fila dentro do processo da API (lifespan): consumer group em `relatos:ingestao`, `INSERT … ON CONFLICT DO NOTHING`, depois `XACK`; `XAUTOCLAIM` para pendentes | Render free não tem worker; reprocessar não duplica nem perde | 2026-12-15 | Active |
| IP do limite anônimo = 3º valor da direita de `X-Forwarded-For` (substitui "o último") | Medido no Render: os 2 últimos são proxies; os da esquerda são forjáveis | 2026-12-15 | Active |
| Turnstile: `VITE_TURNSTILE_SITE_KEY` (Vercel) e `TURNSTILE_SECRET` (Render); chaves de teste da Cloudflare em dev/CI | Chaves já cadastradas, segundo Ricardo | 2026-12-15 | Active |
| Peso do relato (1,0 logado; 0,5 anônimo) derivado de `anonimo`, lido pela moderação | Coluna já existe no schema | 2026-12-15 | Active |
| Decisões simultâneas sobre o mesmo relato: a segunda recebe 409 (componente concorrente da moderação) | Unicidade já garantida no schema | 2026-12-15 | Active |
| M01 atualiza por polling de 15 s; moderador vê o e-mail do autor ou "Anônimo" | Sem WebSocket/SSE; autor só na rota restrita | 2026-12-15 | Active |
| Um pino por grupo de duplicatas (mesma categoria, ≤ 15 m): o mais recente, com a confiabilidade do grupo | Hoje `relatos_publicos` devolve todos; a view muda na Fase 3 | 2026-12-15 | Active |
| Confiabilidade recalculada só na aprovação, para todo o grupo; `ultima_confirmacao` = data da aprovação; decaimento na leitura | Uma única fonte de verdade | 2026-12-15 | Active |
| Base do frontend (router, mapa, cliente HTTP, layout) feita pelo José; Ricardo usa mock do contrato até lá | Evita conflito em `web/` | 2026-12-15 | Proposed (aguarda José) |
| Semente gravada como `aprovado`/`osm_semente`, com confiabilidade de uma função da moderação | Só a moderação define confiabilidade | 2026-12-15 | Proposed (aguarda José) |
| R03 também oferece `acesso_geral` e `barreira_fisica`; filtro do contrato passa de 4 para 6 categorias | Mesmo vocabulário para semente e usuários | 2026-12-15 | Proposed (aguarda José) |
| Desempenho e instruções de uso no `README.md` final, sem relatório separado | Evita duplicação | 2026-12-15 | Active |

## Success Metrics

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| p95 `GET /relatos` (Locust) | < 500ms | - | Not started |
| Relatos perdidos em pico 500 req/s | 0 | - | Not started |
| Requisições fora do contrato processadas | 0 (todas 422) | - | Not started |
| Testes de regras críticas | 100% passando | - | Not started |
| Relatos persistidos aptos a consulta radial | 100% | - | Not started |
| Telas implementadas | 10/10 | 0/10 | Not started |
| Deploy só com CI verde (CI comprovadamente falha quando deve) | Sim | Sim (PR #4; run 48840184045) | ✓ Met |
| Decaimento de confiabilidade aplicado e testado | Sim | - | Not started |

## Tech Stack / Tools

| Layer | Technology | Notes |
|-------|------------|-------|
| Frontend | React + react-leaflet (mobile-first) | Tiles OSM; WCAG 2.2 AA |
| Backend | Python + FastAPI + Pydantic | Rotas async |
| Banco | PostgreSQL + PostGIS | `Geometry(Point, 4326)` |
| Fila/rate limit | Redis | Buffer de ingestão + limite anônimo |
| Captcha | Cloudflare Turnstile | Relato anônimo |
| Testes/carga | Pytest, Locust | Contrato OpenAPI + regras críticas |
| Infra local | Docker Compose | api, postgis, redis, web |
| CI | GitHub Actions | lint + pytest + checagem de contrato |
| Hosting | Vercel (web), Render (API), Neon (DB), Upstash (Redis) | Free tiers |

## Specialized Flows

See: .paul/SPECIAL-FLOWS.md

Quick Reference:
- /impeccable → Telas/componentes React
- /code-review → Todo código antes do UNIFY
- /security-review → Auth, papéis, captcha, rate limit, privacidade
- /dataviz → Agregação/gráficos/exportação do módulo mapa

## Links

| Resource | URL |
|----------|-----|
| Repository | github.com/ddea-ufpb/rampa |
| Production | https://rampa-web-tau.vercel.app (web) · https://rampa-k7zy.onrender.com/api/saude (API) |
| Documentation | `arquitetura/README.md` |

---
*PROJECT.md — Updated when requirements or context change*
*Last updated: 2026-12-15 after Ricardo's answers (PR #8)*
*Created: 2026-11-30*
