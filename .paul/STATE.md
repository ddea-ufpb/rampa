---
description: "rampa — current position and accumulated context"
type: ProjectState
about: "rampa"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-30)

**Core value:** Pessoas com deficiência e acompanhantes sabem, antes de sair de casa, se o caminho e o destino são utilizáveis — por relatos moderados com confiabilidade atualizada no tempo.
**Current focus:** v0.1 — Fase 1 Fundação (próximo: 01-03 CI + deploy)

## Current Position

Milestone: v0.1 Initial Release
Phase: 1 of 6 (Fundação) — In Progress
Plan: 01-02 complete (2 of 3)
Status: Ready for next PLAN
Last activity: 2026-11-30 — Closed loop 01-02 (Scaffold + schema)

Progress:
- Milestone: [█░░░░░░░░░] 11%
- Phase 1: [██████░░░░] 67%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ✓     [Loop complete - ready for next PLAN]
```

## Accumulated Context

### Decisions
- Frontend React + react-leaflet; backend FastAPI + PostGIS + Redis (ADRs 0001–0003)
- Confiabilidade: score 0–1 por concordância × decaimento por meia-vida
- Relato anônimo permitido (Turnstile + rate limit Redis); logado tem peso maior
- Deploy: Vercel + Render + Neon + Upstash, só com CI verde
- OSM (`coleta/`) entra como semente "dado externo"; coleta segue em paralelo
- Layout: código por módulo em modulos/<nome>/ (uv workspace), nucleo/ compartilhado, api/ compõe routers
- 01-02: portas do host 55432/56379/58000 em 127.0.0.1; autor_id ON DELETE RESTRICT; regras de dados como CHECK nomeado + teste
- 01-01: POST /relatos → 202; moderação em /moderacao/*; confiabilidade = (1−0,5^Σpesos)×0,5^(dias/180) (ADR-0004)

### Deferred Issues
- Divergências tela × OpenAPI (rotas de moderação, 201 vs 202, bbox, array de categorias) — ver PROJECT.md
- CONTRATOS.md, FI-01 e teste de independência ainda não existem
- Gabarito com 39 itens (script prevê 40)

### Blockers/Concerns
- 01-03 aguarda respostas 🔴 do grupo em .paul/phases/01-fundacao/01-03-PERGUNTAS.md (contas, segredos, evidência do CI)
- Prazo curto: 17 dias, 2 pessoas, 4 módulos
- Cold start do Render free vs meta p95 < 500ms

## Session Continuity

Last session: 2026-11-30
Stopped at: Plan 01-02 complete (loop closed)
Next action: Grupo responde 01-03-PERGUNTAS.md; depois /paul:plan para 01-03 (CI + deploy)
Resume file: .paul/phases/01-fundacao/01-02-SUMMARY.md

---
*STATE.md — Updated after every significant action*
