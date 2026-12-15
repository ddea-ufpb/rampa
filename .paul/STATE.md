---
description: "rampa — current position and accumulated context"
type: ProjectState
about: "rampa"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-15)

**Core value:** Pessoas com deficiência e acompanhantes sabem, antes de sair de casa, se o caminho e o destino são utilizáveis — por relatos moderados com confiabilidade atualizada no tempo.
**Current focus:** v0.1 — Fase 2 Relato (escopo completo; nova data de entrega a confirmar)

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 6 (Relato) — In Progress
Plan: 02-03 created, awaiting approval
Status: PLAN created, ready for APPLY
Last activity: 2026-12-15 — fila verificada em produção (PR #10); criado .paul/phases/02-relato/02-03-PLAN.md

Progress:
- Milestone: [██░░░░░░░░] 17% (1 de 6 fases)
- Phase 2: [█████░░░░░] 50% (2 de 4 planos)

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ○        ○     [Plan created, awaiting approval]
```

## Accumulated Context

### Decisions
- Frontend React + react-leaflet; backend FastAPI + PostGIS + Redis (ADRs 0001–0003)
- Confiabilidade = (1−0,5^Σpesos)×0,5^(dias/180) (ADR-0004); relato anônimo com Turnstile + rate limit
- Layout por módulo em modulos/<nome>/ (uv workspace); nucleo/ compartilhado; api/ compõe routers
- 01-03: 4 checks obrigatórios na main protegida (bypass de admin); deploy só em push na main após CI verde
- 01-03: merges na main só pelo Ricardo (Vercel Hobby); Render com conexão direta do Neon; migrations no boot com advisory lock; mudanças de API aditivas (expand/contract)
- 02-01: moderador conferido no banco por exigir_moderador; promover conta exige a senha atual; erros via nucleo.erros.ErroApi
- 02-02: contrato C1 é a tabela relato (pendente); stream interno ao relato, consumido no processo da API
- Responsáveis: Ricardo fases 2–3, José fases 4–5
- 2026-12-15 (PR #8): escopo completo, 10 telas; consumidor no processo da API; um pino por grupo; demais decisões em PROJECT.md

### Deferred Issues
- 02-03 (limite por IP): o Render não documenta a posição do visitante em X-Forwarded-For; o último valor (decisão do grupo) pode ser um proxy. Medir em produção antes de ativar limites
- 02-03: `/auth/*` publicado sem limite de tentativas e com fila de hash sem teto; o limitador deve cobrir login e registro
- Produção tem 1 conta e 1 relato de teste (teste-fila-69794760@example.com; pendente): rejeitar na Fase 3 ou apagar no banco
- 02-02: repetir envio após timeout cria segundo relato (sem chave de idempotência); moderação trata como duplicata
- Fase 4: consulta deve mapear a view campo a campo (view expõe `geom`)
- Fase 6: job deploy publica Vercel sem esperar o Render ficar live; até lá, mudanças de API só aditivas

### Blockers/Concerns
- Prazo: Ricardo informa que 17/12 foi reajustado com o professor; nova data desconhecida. Fases 2–6 sem data até confirmar
- José não respondeu: G1, G2.4, G6.7, 22, 24 e toda a Parte J. Bloqueia a Fase 4, a base do frontend e, por consequência, as telas da Fase 2; o backend da Fase 2 não depende dele
- "Visão do gestor" não é uma das 10 telas especificadas: seria a 11ª e não tem arquivo em `telas/`
- `VITE_API_URL` e chaves do Turnstile foram informadas pelo Ricardo, mas só dá para comprovar no primeiro uso
- FI-01: seções 7 e 8 do Ricardo vazias (ele autorizou rascunho a partir das respostas); FI-01 do José não existe
- Rótulos LLM de coleta/dados.jsonl contradizem tags OSM — semente usa regra fixa (Fase 4)
- Cold start do Render free: 53 s medido (warm 1,6 s) vs meta p95 < 500 ms — medir p95 local/aquecido (já previsto em PROJECT.md)
- Entrega: print do PR #4 a cargo do Ricardo

### Git State
Branch: fase-02-relato-anonimo (a partir da main, após o PR #10)
Feature branches merged: none

## Session Continuity

Last session: 2026-12-15
Stopped at: Plan 02-03 created
Next action: aprovar e rodar /paul:apply .paul/phases/02-relato/02-03-PLAN.md; cobrar respostas do José
Resume file: .paul/phases/02-relato/02-03-PLAN.md

---
*STATE.md — Updated after every significant action*
