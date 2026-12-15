---
description: "rampa — milestone and phase structure"
type: Roadmap
about: "rampa"
---

# Roadmap: Rampa

## Overview

Da especificação (Trabalho 1) ao sistema publicado: primeiro a fundação comum (contratos
reconciliados, scaffold, schema com restrições, CI e deploy com portão), depois os quatro módulos
como fatias verticais (backend + telas) — relato, moderação, consulta e mapa — e por fim a entrega
com carga, deploy final e documentação. Entrega final: nova data a confirmar (era 2026-12-17). Equipe de 2: após a Fase 1, as
fases 2+3 (Ricardo) e 4+5 (José) correm em paralelo.

**Replanejamento 2026-12-10:** Fase 1 atrasou (meta 03/12). Novas datas-alvo abaixo; folga zero.

**Replanejamento 2026-12-15:** segundo Ricardo (PR #8), o prazo de 17/12 foi reajustado; escopo volta a
ser completo (10 telas). Datas das fases 2–6 ficam a redefinir até haver nova data de entrega.

## Current Milestone

**v0.1 Initial Release** (v0.1.0)
Status: In progress
Phases: 1 of 6 complete (17%)

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with [INSERTED])

| Phase | Name | Plans | Status | Completed |
|-------|------|-------|--------|-----------|
| 1 | Fundação | 3/3 | ✅ Complete | 2026-12-15 |
| 2 | Relato | 3/4 | In progress | - |
| 3 | Moderação | TBD | Not started | - |
| 4 | Consulta | TBD | Not started | - |
| 5 | Mapa e Gestor | TBD | Not started | - |
| 6 | Entrega | TBD | Not started | - |

## Phase Details

### Phase 1: Fundação

**Goal:** Base comum executável: contrato único e reconciliado, scaffold com schema que impõe as regras de dados, CI que falha quando deve e deploy que só publica com CI verde.
**Depends on:** Nothing (first phase)
**Research:** Unlikely (stack decidida nas ADRs; deploy free tier já escolhido)
**Target:** 2026-12-11 (era 03/12)

**Scope:**
- CONTRATOS.md + openapi.yaml executável (resolve divergências tela × API)
- Scaffold `api/` (FastAPI) e `web/` (React), docker compose (PostGIS, Redis)
- Migrations com restrições no schema + testes
- GitHub Actions (lint, pytest, contrato) + deploy Vercel/Render com portão

**Plans:**
- [x] 01-01: Contratos reconciliados (CONTRATOS.md, openapi.yaml, REQs/ADRs/telas sincronizados)
- [x] 01-02: Scaffold + docker compose + schema PostGIS com restrições + pytest
- [x] 01-03: CI que falha quando deve + deploy só com CI verde

### Phase 2: Relato

**Goal:** Cidadão envia relato (logado ou anônimo com captcha e limite) que entra na fila sem perda e aparece como `pendente`.
**Depends on:** Phase 1 (contrato e schema)
**Research:** Likely (Turnstile server-side, padrão de consumidor Redis em FastAPI)
**Target:** a redefinir (era 13/12) — Ricardo

**Scope:**
- Auth (registro/login, papéis), `POST /relatos` → 202 + fila Redis + consumidor no processo da API
- CORS para a Vercel e `localhost:5173`
- Relato anônimo: Turnstile + rate limit (429), IP pelo 3º valor da direita de `X-Forwarded-For` (medido no Render)
- Locust em `POST /relatos`: até 500 req/s por 1 min, 0 perdas (local)
- Telas R01–R05

**Plans:**
- [x] 02-01: Auth (registro/login JWT, papéis, CLI de moderador) + CORS
- [x] 02-02: `POST /relatos` logado + stream + consumidor + `GET /relatos/meus`
- [x] 02-03: Relato anônimo (Turnstile + limite por IP), limite no login, Locust 500 req/s
- [ ] 02-04: Telas R01–R05 (depende da base do frontend)

### Phase 3: Moderação

**Goal:** Moderador decide relatos pendentes; sistema detecta duplicatas e mantém confiabilidade (concordância × meia-vida).
**Depends on:** Phase 2 (relatos pendentes existem)
**Research:** Unlikely
**Target:** a redefinir (era 15/12) — Ricardo

**Scope:**
- Fila FIFO, aprovar/rejeitar (REQ-05), detecção de duplicata
- Cálculo e decaimento de confiabilidade (única fonte de verdade); um pino por grupo na view pública
- Telas M01–M02

### Phase 4: Consulta

**Goal:** Qualquer pessoa encontra pontos aprovados por área e categoria com p95 < 500ms.
**Depends on:** Phase 1 (schema); usa duplo do contrato de confiabilidade até a Fase 3 entregar
**Research:** Unlikely
**Target:** a redefinir (era 13/12) — José

**Scope:**
- Migration 0002: categorias `acesso_geral` e `barreira_fisica` (contrato + schema)
- `GET /relatos` por bbox/raio + múltiplas categorias; `GET /relatos/{id}`
- Carga da semente OSM ("dado externo") a partir de `coleta/dados.jsonl`, categoria por regra fixa sobre as tags (não pelo rótulo LLM)
- Locust p95; telas C01–C03

### Phase 5: Mapa e Gestor

**Goal:** Gestor urbano vê barreiras agregadas por região e exporta os dados.
**Depends on:** Phase 4 (consulta)
**Research:** Unlikely
**Target:** a redefinir (era 15/12) — José

**Scope:**
- Agregação por região, exportação CSV/GeoJSON
- Visualização para gestor (/dataviz): tela dedicada, sem especificação em `telas/` (é a 11ª, além das 10)

### Phase 6: Entrega

**Goal:** Sistema publicado, medido e documentado.
**Depends on:** Phases 2–5
**Research:** Unlikely
**Target:** a redefinir (era 16–17/12)

**Scope:**
- Teste de carga 500 req/s sem perda; p95 final
- Deploy final, README com desempenho e instruções de uso, folga para correções
- Print do PR #4 (Ricardo); FI-01 revisados

---
*Roadmap created: 2026-11-30*
*Last updated: 2026-12-15 (respostas do Ricardo, PR #8)*
