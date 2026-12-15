---
description: "rampa — current position and accumulated context"
type: ProjectState
about: "rampa"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-15)

**Core value:** Pessoas com deficiência e acompanhantes sabem, antes de sair de casa, se o caminho e o destino são utilizáveis — por relatos moderados com confiabilidade atualizada no tempo.
**Current focus:** v0.1 — Fase 2 Relato (recortar escopo antes de planejar; entrega 17/12)

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 6 (Relato) — Not started
Plan: Not started
Status: Ready to plan
Last activity: 2026-12-15 — 01-03 unificado; Fase 1 completa; API no Render verificada (/api/saude 200 ok)

Progress:
- Milestone: [██░░░░░░░░] 17% (1 de 6 fases)
- Phase 2: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ○        ○        ○     [Fase 1 completa — pronto para planejar a Fase 2]
```

## Accumulated Context

### Decisions
- Frontend React + react-leaflet; backend FastAPI + PostGIS + Redis (ADRs 0001–0003)
- Confiabilidade = (1−0,5^Σpesos)×0,5^(dias/180) (ADR-0004); relato anônimo com Turnstile + rate limit
- Layout por módulo em modulos/<nome>/ (uv workspace); nucleo/ compartilhado; api/ compõe routers
- 01-03: 4 checks obrigatórios na main protegida (bypass de admin); deploy só em push na main após CI verde
- 01-03: merges na main só pelo Ricardo (Vercel Hobby); Render com conexão direta do Neon; migrations no boot com advisory lock; mudanças de API aditivas (expand/contract)
- Responsáveis: Ricardo fases 2–3, José fases 4–5

### Deferred Issues
- Fase 2 (rate limit por IP): `--forwarded-allow-ips='*'` deixa cliente forjar X-Forwarded-For; usar o hop mais à direita (proxy do Render), não `request.client.host`
- Fase 4: consulta deve mapear a view campo a campo (view expõe `geom`)
- Fase 6: job deploy publica Vercel sem esperar o Render ficar live; até lá, mudanças de API só aditivas

### Blockers/Concerns
- Prazo: 2 dias (15→17/12); Fases 2–5 só têm o scaffold no repositório; metas das Fases 2 e 4 (13/12) venceram. Recortar escopo com Ricardo e José (perguntar se há trabalho local não enviado) antes de planejar
- FI-01: seções 7 e 8 (OBR) do Ricardo vazias; FI-01 do José não existe
- Rótulos LLM de coleta/dados.jsonl contradizem tags OSM — semente usa regra fixa (Fase 4)
- Cold start do Render free: 53 s medido (warm 1,6 s) vs meta p95 < 500 ms — medir p95 local/aquecido (já previsto em PROJECT.md)
- Entrega: print do PR #4 (CI vermelho, merge bloqueado) ainda não tirado

### Git State
Branch: fase-01-fechamento (PR para main; merge pelo Ricardo)
Feature branches merged: none

## Session Continuity

Last session: 2026-12-15
Stopped at: Fase 1 completa, pronto para planejar a Fase 2
Next action: recortar escopo das Fases 2–6 com o grupo e então /paul:plan da Fase 2
Resume file: .paul/ROADMAP.md

---
*STATE.md — Updated after every significant action*
