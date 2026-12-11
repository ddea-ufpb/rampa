---
description: "rampa — current position and accumulated context"
type: ProjectState
about: "rampa"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-30)

**Core value:** Pessoas com deficiência e acompanhantes sabem, antes de sair de casa, se o caminho e o destino são utilizáveis — por relatos moderados com confiabilidade atualizada no tempo.
**Current focus:** v0.1 — Fase 1 Fundação (01-03 CI + deploy)

## Current Position

Milestone: v0.1 Initial Release
Phase: 1 of 6 (Fundação) — In Progress
Plan: 01-03 APPLY — tasks 1–3 feitas; falta checkpoint final (merge PR #2 + deploy)
Status: APPLY em andamento, aguardando 1º deploy (Render + merge pelo Ricardo)
Last activity: 2026-12-10 — CI verde no PR #2; main protegida; PR demo #4 bloqueado e fechado; /code-review e /security-review rodados

Progress:
- Milestone: [█░░░░░░░░░] 11%
- Phase 1: [██████░░░░] 67%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ◐        ○     [APPLY: aguardando checkpoint final]
```

## Accumulated Context

### Decisions
- Frontend React + react-leaflet; backend FastAPI + PostGIS + Redis (ADRs 0001–0003)
- Confiabilidade: score 0–1 por concordância × decaimento por meia-vida
- Relato anônimo permitido (Turnstile + rate limit Redis); logado tem peso maior
- Deploy: Vercel + Render + Neon + Upstash, só com CI verde
- OSM (`coleta/`) entra como semente "dado externo"; coleta segue em paralelo
- 2026-12-10: respostas do grupo processadas (01-03-PERGUNTAS.md): Ricardo fases 2–3, José fases 4–5; Vercel via CLI; categorias acesso_geral/barreira_fisica; fotos e exclusão de conta fora da v0.1
- Layout: código por módulo em modulos/<nome>/ (uv workspace), nucleo/ compartilhado, api/ compõe routers
- 01-02: portas do host 55432/56379/58000 em 127.0.0.1; autor_id ON DELETE RESTRICT; regras de dados como CHECK nomeado + teste
- 2026-12-10: merges na main só pelo Ricardo (Vercel Hobby exige autor do time); PR #2 mergeado como admin
- 01-01: POST /relatos → 202; moderação em /moderacao/*; confiabilidade = (1−0,5^Σpesos)×0,5^(dias/180) (ADR-0004)

### Deferred Issues
- Fase 2 (rate limit por IP): `--forwarded-allow-ips='*'` deixa cliente forjar X-Forwarded-For; limitar por IP deve usar o hop mais à direita (o do proxy do Render), não `request.client.host` — /code-review 01-03
- Fase 6: job deploy publica Vercel sem esperar o Render ficar live (hook só enfileira); até lá, mudanças de API só aditivas (ver DEPLOY.md)
- Consulta (Fase 4) deve mapear a view campo a campo (view expõe `geom`)

### Blockers/Concerns
- Prazo: 7 dias (10→17/12); Fase 1 atrasada 7 dias — roadmap replanejado sem folga
- FI-01: seções 7 e 8 (OBR) do Ricardo estão vazias; FI-01 do José não existe
- Rótulos LLM de coleta/dados.jsonl contradizem tags OSM — semente deve usar regra fixa (Fase 4)
- 1º deploy (merge do PR #2, 2026-12-10) falhou: Render sem configuração (Ricardo vai configurar); Vercel bloqueou com TEAM_ACCESS_REQUIRED (autor do merge fora do time Hobby)
- Prazo curto: 17 dias, 2 pessoas, 4 módulos
- Cold start do Render free vs meta p95 < 500ms

## Session Continuity

Last session: 2026-12-10
Stopped at: 01-03 APPLY, checkpoint final (1º deploy pendente)
Next action: Ricardo configura Render e faz merge do PR docs/deploy-merge-ricardo (dispara deploy); verificar /api/saude e URL Vercel; depois /paul:unify
Resume file: .paul/phases/01-fundacao/01-03-PLAN.md

---
*STATE.md — Updated after every significant action*
