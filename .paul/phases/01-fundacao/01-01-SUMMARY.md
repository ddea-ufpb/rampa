---
phase: 01-fundacao
plan: 01
subsystem: api
tags: [openapi, contratos, ears, madr, confiabilidade]

requires: []
provides:
  - "arquitetura/contratos/openapi.yaml — contrato HTTP único e válido (OpenAPI 3.1, 11 operações)"
  - "CONTRATOS.md — módulos, contratos C1–C4, duplos, teste de independência"
  - "REQ-06..REQ-11, ADR-0004 (confiabilidade), ADR-0005 (deploy)"
affects: [01-02 schema, 01-03 CI de contrato, fase 2 relato, fase 3 moderacao, fase 4 consulta, fase 5 mapa]

tech-stack:
  added: [openapi-spec-validator (verificação)]
  patterns:
    - "openapi.yaml é a fonte de verdade; telas citam rotas com prefixo /api"
    - "View relatos_publicos como contrato de leitura (C2/C3)"

key-files:
  created: [arquitetura/contratos/openapi.yaml, CONTRATOS.md, arquitetura/adr/ADR-0004.md, arquitetura/adr/ADR-0005.md]
  modified: [arquitetura/requisitos.md, arquitetura/glossario.md, arquitetura/README.md, arquitetura/contratos/openapi-rampa.md, telas/C01-mapa.md, telas/C03-filtro.md, telas/M01-fila.md, telas/M02-auditoria.md, telas/R01-login.md, telas/R03-formulario.md]

key-decisions:
  - "POST /relatos responde 202 (ingestão assíncrona via Redis)"
  - "Rotas de moderação sob /moderacao/* (fila, relatos/{id})"
  - "Confiabilidade = (1 − 0,5^Σpesos) × 0,5^(dias/180); pesos 1,0/0,5/0,3; concordância 15 m"
  - "Anônimo: captcha obrigatório sem Authorization; 5 relatos/h por origem → 429"

patterns-established:
  - "Schemas públicos nunca carregam autor; RelatoModeracao é a única visão com autor_rotulo"
  - "Cada contrato entre módulos tem um duplo nomeado (Duplo C1..C4)"

duration: ~30min
started: 2026-11-30T17:30:00-03:00
completed: 2026-11-30T18:05:00-03:00
description: "Contrato OpenAPI 3.1 válido e reconciliado com as telas, CONTRATOS.md com 4 contratos e duplos, REQ-06..11 e ADRs de confiabilidade e deploy"
type: Summary
about: "rampa"
---

# Phase 1 Plan 01: Contratos Reconciliados Summary

**Contrato OpenAPI 3.1 único e válido (11 operações), sem divergências com as 10 telas; CONTRATOS.md com 4 contratos entre módulos, um duplo para cada e teste de independência; REQ-06..REQ-11, ADR-0004 (fórmula de confiabilidade) e ADR-0005 (deploy).**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~30 min |
| Started | 2026-11-30T17:30-03:00 |
| Completed | 2026-11-30T18:05-03:00 |
| Tasks | 3 completed (3 PASS, 0 GAP, 0 DRIFT) |
| Files modified | 14 (4 criados, 10 modificados) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Contrato OpenAPI válido e único | Pass | `openapi-spec-validator` → `arquitetura/contratos/openapi.yaml: OK`; openapi-rampa.md marcado como substituído |
| AC-2: Divergências tela × API resolvidas | Pass | Script de cruzamento: 11 rotas citadas nas telas, 0 ausentes no contrato; POST /relatos → 202; GET /relatos com bbox ou lat/lng/raio_m + categorias[] |
| AC-3: Confiabilidade e relato anônimo no contrato | Pass | Relato: confiabilidade 0..1, origem, sem autor (`additionalProperties: false`); NovoRelato com captcha_token; POST /relatos documenta 401/422/429 (+Retry-After) |
| AC-4: CONTRATOS.md com módulos, contratos e duplos | Pass | 4 módulos com donos de escrita; C1–C4; Duplo C1..C4; frase normativa presente; independência "Sim" nos 4 |
| AC-5: Requisitos, ADRs e glossário sincronizados | Pass | 11 REQs (`grep -c` = 11); ADR-0004 e ADR-0005 criadas; glossário +5 termos |

## Accomplishments

- Contrato HTTP executável que servirá de base para schema (01-02), teste de contrato no CI (01-03) e mock server do frontend (Duplo C4).
- Regra "somente moderação escreve confiabilidade" tornou-se verificável: definida em CONTRATOS.md, no `description` do openapi e materializada na view `relatos_publicos` (C2/C3).
- Pré-requisito do README "CONTRATOS.md + teste de independência" atendido.

## Task Commits

Nenhum commit realizado (preferência `auto_commit: false` implícita; commit da fase ocorre na transição).

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `arquitetura/contratos/openapi.yaml` | Created | Contrato OpenAPI 3.1 — fonte de verdade |
| `CONTRATOS.md` | Created | Módulos, contratos C1–C4, duplos, confiabilidade, independência |
| `arquitetura/adr/ADR-0004.md` | Created | Fórmula e parâmetros de confiabilidade |
| `arquitetura/adr/ADR-0005.md` | Created | Deploy Vercel/Render/Neon/Upstash com CI verde |
| `arquitetura/requisitos.md` | Modified | +REQ-06..REQ-11 (EARS) |
| `arquitetura/glossario.md` | Modified | +Confiabilidade, Meia-vida, Duplicata, Semente, Relato anônimo |
| `arquitetura/README.md` | Modified | Índice com ADR-0004/0005, openapi.yaml, CONTRATOS.md |
| `arquitetura/contratos/openapi-rampa.md` | Modified | Aviso de substituição (mantido como histórico) |
| `telas/C01,C03,M01,M02,R01,R03` | Modified | Apenas a linha "Requisitos contrato" alinhada ao openapi.yaml |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| 202 em POST /relatos | Ingestão é assíncrona (Redis) | R04 renderiza sobre 202; testes esperam 202 |
| Rotas de moderação em `/moderacao/*` | Separação por módulo dono | M01/M02 atualizadas; autorização por prefixo |
| `bbox` como array `minLng,minLat,maxLng,maxLat` | Ordem GeoJSON/PostGIS (`ST_MakeEnvelope`) | Frontend envia nessa ordem |
| Raio máx. 5000 m | Regra de banda da C01 | 422 acima disso |
| `RelatoModeracao.autor_rotulo` = e-mail (logado) ou null | Moderador precisa avaliar origem; público nunca vê | Revisar em /security-review na Fase 3 |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 0 | - |
| Scope additions | 1 | Pequena, necessária para M02 |
| Deferred | 1 | Cosmético |

**Total impact:** Adição essencial, sem scope creep.

### Scope Additions

**1. [API] `GET /moderacao/relatos/{id}` (operationId `get_relato_moderacao`)**
- **Found during:** Task 1
- **Issue:** M02 (Auditoria) precisa abrir relatos `pendente`; a rota pública `GET /relatos/{id}` só retorna aprovados (REQ-04).
- **Fix:** Rota restrita ao papel moderador retornando `RelatoModeracao`; M02 passou a citá-la.
- **Files:** openapi.yaml, telas/M02-auditoria.md
- **Verification:** validador OK; cruzamento telas × contrato sem ausências.

### Deferred Items

- R04 ainda cita "HTTP 202/201" na linha de regra (seção fora do escopo). Alinhar para 202 ao implementar R04 (Fase 2).

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| REQ-05 e último termo do glossário aparecem como alterados no diff | Só foi acrescentada a quebra de linha final ausente; texto idêntico |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /impeccable | - | - | N/A — sem UI |
| /code-review | - | - | N/A — sem código de aplicação |
| /security-review | - | - | N/A — contrato apenas; revisar na implementação (Fase 2/3) |
| /dataviz | - | - | N/A |

Skill audit: nenhum tipo de trabalho mapeado ocorreu neste plano — sem lacunas.

## Next Phase Readiness

**Ready:**
- Contrato pronto para derivar schema e constraints (01-02): enums Categoria/Status/Origem, coordenada ≠ (0,0), view `relatos_publicos`.
- Contrato pronto para teste de contrato no CI (01-03) e mock server (Duplo C4).

**Concerns:**
- Parâmetros de confiabilidade (pesos, 15 m, 180 dias) são estimativas sem dado de campo.
- Decaimento depende da data de leitura → tempo injetável nos testes.

**Blockers:**
- None

---
*Built with PAUL Framework v1.4 · https://chrisai.cv/skool · https://youtube.com/@chris-ai-systems*
*Phase: 01-fundacao, Plan: 01*
*Completed: 2026-11-30*
