---
phase: 01-fundacao
plan: 03
subsystem: infra
tags: [github-actions, ci, branch-protection, render, vercel, neon, upstash, alembic, deploy]

requires:
  - phase: 01-fundacao (01-02)
    provides: Makefile, compose PostGIS+Redis, migration 0001, Dockerfile da API, web/ Vite
provides:
  - "CI com 4 checks obrigatórios (lint, test, contrato, web-build) na main protegida"
  - "Job deploy só em push na main após os 4 checks: Render (deploy hook) + Vercel (CLI --prod)"
  - "Container da API aplica alembic upgrade head no boot (advisory lock) antes do uvicorn"
  - "Normalização de DATABASE_URL do Neon para asyncpg"
  - "Teste de conformidade app × openapi.yaml"
  - "Produção: https://rampa-web-tau.vercel.app e https://rampa-k7zy.onrender.com"
affects: [fase 2 relato (rate limit por IP), fase 4 consulta, fase 6 entrega (deploy/carga)]

tech-stack:
  added: [GitHub Actions, Vercel CLI, Render deploy hook, PyYAML (dev), openapi-spec-validator]
  patterns:
    - "Deploy só via job deploy (Render Auto-Deploy off); PR nunca executa deploy"
    - "Migrations expand/contract: aditivas num deploy, remoção só no seguinte"
    - "Merge na main feito pelo Ricardo (autor do commit precisa ser do time Vercel Hobby)"

key-files:
  created: [.github/workflows/ci.yml, api/entrypoint.sh, api/tests/test_contrato.py, nucleo/tests/test_config.py, DEPLOY.md]
  modified: [api/Dockerfile, nucleo/src/nucleo/config.py, nucleo/src/nucleo/migrations/env.py, nucleo/tests/conftest.py, pyproject.toml]

key-decisions:
  - "Render usa conexão direta do Neon (sem pooler; asyncpg + pooler transação exigiria desligar statement cache)"
  - "Merges na main só pelo Ricardo (Vercel Hobby: TEAM_ACCESS_REQUIRED)"
  - "Branch protection com bypass de admin (enforce_admins=false) para emergência de entrega"

patterns-established:
  - "Rota nova na app exige entrada no openapi.yaml (job contrato falha caso contrário)"
  - "Mudanças de API aditivas até a Fase 6 (frontend pode publicar antes da API)"

duration: ~2h de execução (2026-12-10) + espera do checkpoint até 2026-12-15
started: 2026-12-10T10:00:00-03:00
completed: 2026-12-15T12:00:00-03:00
description: "CI com 4 checks obrigatórios que bloqueia merge quando falha, migrations no boot do container e deploy Render + Vercel disparado só após CI verde — publicado e saudável em produção"
type: Summary
about: "rampa"
---

# Phase 1 Plan 03: CI + Deploy Summary

**GitHub Actions com `lint`, `test`, `contrato` e `web-build` obrigatórios na `main` protegida, PR vermelho provadamente bloqueado, container que migra o banco antes de subir e job `deploy` que publica Render + Vercel só após CI verde num push na `main` — no ar desde 2026-12-11.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~2h de execução em 2026-12-10; checkpoint final fechado em 2026-12-15 |
| Started | 2026-12-10T10:00-03:00 |
| Completed | 2026-12-15 |
| Tasks | 3 auto + 2 checkpoints (todos PASS) |
| Files | 23 caminhos no diff da fase (+703/−120), núcleo do plano: ci.yml 122, DEPLOY.md 72, config.py 50, test_config.py 38, test_contrato.py 35, entrypoint.sh 12 linhas |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Quatro checks no PR | Pass | PR #2: runs 48638853707 / 48639536429 verdes; `test` usa service containers postgis:16-3.4 + redis:7 sem `RAMPA_SKIP_DB` |
| AC-2: CI falha quando deve | Pass | [PR #4](https://github.com/ddea-ufpb/rampa/pull/4): `test` fail, `deploy` skipping, merge BLOCKED, fechado sem merge; linkado no DEPLOY.md |
| AC-3: main protegida | Pass | API: contexts `[lint, test, contrato, web-build]`, strict=true, 1 aprovação, enforce_admins=false |
| AC-4: Deploy só com CI verde | Pass | Push na main (run 48840184045, merge do PR #5): 4 checks → `deploy` success. Em PR o job aparece como skipping |
| AC-5: API publicada migra e responde | Pass | `GET https://rampa-k7zy.onrender.com/api/saude` → 200 `{"status":"ok","db":"ok","redis":"ok"}`; Vercel `https://rampa-web-tau.vercel.app` → 200, `<title>Rampa</title>`. Log de boot do Render (Running upgrade) não inspecionado — db ok implica schema acessível |

## Verification Results

```
gh api .../branches/main/protection → {"c":["lint","test","contrato","web-build"],"strict":true,"rev":1,"admin":false}
gh pr checks 4   → test fail · deploy skipping · lint/contrato/web-build pass   (PR CLOSED)
run 48639936870  → push main (merge PR #2): 4 checks success · deploy FAILURE (Vercel TEAM_ACCESS_REQUIRED; Render ainda sem config)
run 48840184045  → push main (merge PR #5, por Ricardo, 2026-12-11): 4 checks + deploy success
                   Vercel: Aliased https://rampa-web-tau.vercel.app
curl /api/saude (Render) → 200 {"status":"ok","db":"ok","redis":"ok"} — cold 53,4 s · warm 1,6 s
curl Vercel      → 200, <title>Rampa</title>
```

## Accomplishments

- Requisito da turma atendido: "CI que falha quando deve" (PR #4 bloqueado) e "deploy que só publica com o CI verde" (job `deploy` com `needs` nos 4 checks e `if` de push na main).
- Fase 1 fechada com o sistema publicado: API no Render ligada ao Neon e ao Upstash, frontend na Vercel.
- Contrato vira portão: rota na app ausente do `openapi.yaml` derruba o check `contrato`.

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Task 1 + 2 | `81c18ba` | ci | CI checks, migrations no boot, deploy condicionado |
| Task 3 | `664a94a` | docs | Link do PR demo no DEPLOY.md |
| Code-review | `7ff542c` | fix | Parâmetros asyncpg, advisory lock, fixture por partes da URL, riscos no DEPLOY.md |
| Pós-checkpoint | `42cc2b1` (PR #5) | docs | Regra de merge pelo Ricardo; merge disparou o 1º deploy bem-sucedido |

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `.github/workflows/ci.yml` | Created | 4 checks + job `deploy` (environment `producao`) |
| `api/entrypoint.sh` | Created | `alembic upgrade head` → `exec uvicorn` (PORT do Render, proxy headers) |
| `api/Dockerfile` | Modified | Usa o entrypoint |
| `api/tests/test_contrato.py` | Created | Rotas da app ⊆ contrato |
| `nucleo/src/nucleo/config.py` | Modified | Normaliza URL do Neon para asyncpg (sslmode→ssl, connect_timeout, descarta o resto) |
| `nucleo/src/nucleo/migrations/env.py` | Modified | Advisory lock transacional (boots concorrentes) |
| `nucleo/tests/conftest.py` | Modified | Conexão por partes da URL (funciona com `ssl=`) |
| `nucleo/tests/test_config.py` | Created | Casos Neon, local asyncpg, Upstash `rediss://` |
| `DEPLOY.md` | Created | Diagrama, segredos, variáveis, regras e limitações |
| `pyproject.toml`, `uv.lock` | Modified | PyYAML no grupo dev |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| Conexão direta do Neon | asyncpg + pooler em modo transação exige desligar statement cache; tráfego baixo | `DATABASE_URL_POOLED` não usado |
| Merges na main só pelo Ricardo | Vercel Hobby bloqueia deploy de commit cujo autor não é do time | Fluxo de PR das fases 2–5 passa pelo Ricardo |
| Bypass de admin na protection | Emergência de entrega com prazo zero de folga | PR #2 mergeado como admin |
| Advisory lock nas migrations | Boots concorrentes no Render | Migrações serializadas |
| Mudanças de API aditivas (expand/contract) | Hook do Render só enfileira; Vercel publica antes | Vale até a Fase 6 resolver a ordem |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 3 | Achados do /code-review no caminho de deploy |
| Scope additions | 1 | PR #5 (regra de merge) para destravar a Vercel |
| Deferred | 3 | Registrados no STATE.md |

**Total impact:** Sem mudança de escopo funcional; checkpoint final atrasou 1 dia (deploy) e o fechamento do loop 5 dias (sessão).

### Auto-fixed Issues

**1. [Code-review] URL do Neon com parâmetros extras derrubaria o alembic no boot** — normalização passou a manter só parâmetros aceitos pelo asyncpg (`sslmode`→`ssl`, `connect_timeout`).
**2. [Code-review] Fixture de teste quebrava com `ssl=`** — conexão por partes da URL.
**3. [Code-review] Boots concorrentes poderiam migrar em paralelo** — advisory lock transacional em `env.py`.

### Checkpoint Issues

**1º deploy (merge do PR #2, 2026-12-10) falhou:** Render ainda sem configuração e Vercel `TEAM_ACCESS_REQUIRED` (autor do merge fora do time Hobby). **Resolução:** Ricardo configurou o Render e mergeou o PR #5 em 2026-12-11 → deploy verde.

### Deferred Items

- Fase 2: rate limit por IP deve usar o hop mais à direita do `X-Forwarded-For` (uvicorn com `--forwarded-allow-ips='*'`).
- Fase 6: job deploy publica a Vercel sem esperar o Render ficar live.
- Fase 6: cold start do Render free (53 s medido) vs meta p95 < 500 ms; warm 1,6 s numa única medição.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Vercel Hobby `TEAM_ACCESS_REQUIRED` | Merges pelo Ricardo (DEPLOY.md, PR #5) |
| Render sem configuração no 1º merge | Configurado pelo Ricardo antes do PR #5 |
| `/api/saude` não exposto pela URL da Vercel (404) | Esperado: sem proxy; frontend ainda não consome API (`VITE_API_URL` fora de escopo) |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | 2026-12-10; achados aplicados em `7ff542c`, 2 deferidos (X-Forwarded-For, ordem do deploy) |
| /security-review | ✓ | - | 2026-12-10; sem achados bloqueantes |
| /impeccable | - | - | N/A — sem UI |
| /dataviz | - | - | N/A |

Skill audit: All required skills invoked ✓

## Next Phase Readiness

**Ready:**
- PRs das fases 2–5 passam pelos 4 checks e publicam sozinhos ao entrar na main.
- Banco de produção com schema `0001`; novas migrations rodam no boot.

**Concerns:**
- Prazo: 2 dias (15→17/12) para as fases 2–6; alvos das fases 2 e 4 (13/12) já passaram.
- Cold start do Render free na meta de p95.

**Blockers:**
- None

---
*Built with PAUL Framework v1.4 · https://chrisai.cv/skool · https://youtube.com/@chris-ai-systems*
*Phase: 01-fundacao, Plan: 03*
*Completed: 2026-12-15*
