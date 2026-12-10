---
phase: 01-fundacao
plan: 02
subsystem: database
tags: [uv, fastapi, postgis, alembic, redis, docker-compose, react, vite, pytest]

requires:
  - phase: 01-fundacao (01-01)
    provides: openapi.yaml, contrato C2/C3 (view relatos_publicos), ADR-0004 (meia-vida)
provides:
  - "uv workspace por módulo: nucleo, api, modulos/{relato,moderacao,consulta,mapa}"
  - "docker compose (PostGIS 16-3.4, Redis 7, api) + Makefile + .env.example"
  - "Migration 0001: enums, CHECKs de dados, índices GIST, view relatos_publicos com decaimento"
  - "37 testes pytest contra banco real (restrições, view, independência, routers, saúde)"
  - "web/ React + TS (Vite) compilando, com atribuição OSM"
affects: [01-03 CI/deploy, fase 2 relato, fase 3 moderacao, fase 4 consulta, fase 5 mapa]

tech-stack:
  added: [uv workspace, FastAPI, SQLAlchemy 2 async, asyncpg, GeoAlchemy2, Alembic, pydantic-settings, redis-py, pytest-asyncio, ruff, React 19, Vite 8, oxlint]
  patterns:
    - "Regras de dados no banco (CHECK nomeados), testadas esperando o nome do constraint"
    - "Migrations escritas à mão (DDL explícito), sem autogenerate"
    - "Testes de schema em transação com rollback sobre banco <db>_test recriado por sessão"
    - "Módulos não importam módulos (teste por AST)"

key-files:
  created: [pyproject.toml, docker-compose.yml, Makefile, nucleo/src/nucleo/migrations/versions/0001_schema_inicial.py, nucleo/src/nucleo/modelos.py, api/src/rampa_api/main.py, nucleo/tests/test_restricoes.py, nucleo/tests/test_view_publica.py]
  modified: [arquitetura/contratos/openapi.yaml (+/saude), .gitignore]

key-decisions:
  - "Código por módulo em modulos/<nome>/src (uv workspace); api/ só compõe routers"
  - "Portas do host 55432/56379/58000 em 127.0.0.1 (evita colisão e exposição)"
  - "autor_id ON DELETE RESTRICT (exclusão de conta tratada depois)"
  - "Decaimento com expoente ≥ 0 (data futura não infla acima de 1)"

patterns-established:
  - "Nova regra de dados = CHECK nomeado na migration + caso parametrizado em test_restricoes.py"
  - "Variáveis RAMPA_*_PORT no .env para portas do host"

duration: ~60min
started: 2026-11-30T18:30:00-03:00
completed: 2026-11-30T19:35:00-03:00
description: "Workspace uv por módulo com FastAPI/React, compose PostGIS+Redis e migration 0001 cujas regras de dados são impostas pelo banco e provadas por 37 testes"
type: Summary
about: "rampa"
---

# Phase 1 Plan 02: Scaffold + Schema Summary

**Esqueleto executável no layout por módulo (uv workspace + FastAPI + React/Vite), PostGIS e Redis via `docker compose`, e migration `0001` que impõe no banco todas as regras de dados do Rampa — provadas por 37 testes pytest contra o PostGIS real.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~60 min |
| Started | 2026-11-30T18:30-03:00 |
| Completed | 2026-11-30T19:35-03:00 |
| Tasks | 3 completed (3 PASS) |
| Files | ~40 caminhos novos/alterados (~720 linhas Python em nucleo/api/testes) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Ambiente sobe com um comando | Pass | `make up` → db/redis/api healthy; `make migrate`/`make downgrade`/`make migrate` OK; `/api/saude` → 200 ok. Porta 58000 (não 8000) — ver desvios |
| AC-2: Restrições de dados impostas pelo banco | Pass | 19 testes de restrição (13 casos de relato inválido + osm_ref único + decisão única + decisão≠pendente + 2 e-mail) e 1 teste com 5 inserções válidas |
| AC-3: View pública respeita REQ-04/09/11 | Pass | Só aprovados; sem autor_id/anonimo/email; decaimento 0,5→0,25 (180 d)→0,125 (360 d); data futura não passa do valor base |
| AC-4: Layout por módulo e independência | Pass | `uv run pytest` 37 passed; teste AST nos 4 módulos sem violações |
| AC-5: Frontend compila | Pass | `npm run lint` e `npm run build` código 0; bundle contém "OpenStreetMap contributors"; `lang="pt-BR"` |

## Verification Results

```
make up            → api/db/redis healthy
make migrate       → Running upgrade -> 0001_schema_inicial
make downgrade     → Running downgrade 0001_schema_inicial ->
make test          → 37 passed in 4.01s
curl /api/saude    → {"status":"ok","db":"ok","redis":"ok"}
make lint          → All checks passed! / 60 files already formatted
openapi-spec-validator → OK
banco parado       → testes de schema falham (7 errors); RAMPA_SKIP_DB=1 → 7 skipped
volume limpo (down -v) → up + migrate + 36 passed (antes das correções do code-review)
```

## Accomplishments

- Fase 1 "banco com as restrições de dados no schema" atendida: coordenada (0,0)/fora de faixa, enums, coerência origem×autor×anonimato, motivo só em rejeição, confiabilidade em [0,1], decisão única — todas recusadas pelo PostgreSQL.
- Contrato C2/C3 materializado: `relatos_publicos` é a única leitura pública, sem autor e com decaimento por meia-vida.
- Independência dos módulos verificada automaticamente (AST), base para o teste de independência do CONTRATOS.md.

## Task Commits

Nenhum commit realizado; commit da fase na transição (após 01-03), salvo pedido do usuário.

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `pyproject.toml`, `uv.lock`, `.python-version` | Created | Workspace uv, ruff, pytest |
| `nucleo/` | Created | config, db, modelos, Alembic (env + 0001), testes de schema |
| `api/` | Created | App FastAPI (`/api/saude` com timeout), Dockerfile, teste de saúde |
| `modulos/*/{pyproject.toml,src,tests}` | Created | 4 pacotes com router vazio + teste de prefixo |
| `docker-compose.yml`, `Makefile`, `.env.example`, `.dockerignore` | Created | Ambiente local reprodutível |
| `web/` | Created | React 19 + TS (Vite 8, oxlint), página inicial com atribuição OSM |
| `arquitetura/contratos/openapi.yaml` | Modified | + `GET /saude` e schema `Saude` |
| `.gitignore` | Modified | + web/node_modules, .pytest_cache, .ruff_cache |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| Código em `modulos/<nome>/src` (uv workspace) | Independência visível; casa com `modulos/<nome>/.paul/` | Cada módulo tem pyproject próprio; api compõe |
| Web fora do compose | Dev com `npm run dev`; deploy na Vercel | PROJECT.md citava web no compose — reconhecido no plano |
| `autor_id` ON DELETE RESTRICT | SET NULL quebraria `ck_relato_autoria` | Exclusão de conta precisa de fluxo próprio (fase 2+) |
| Expoente do decaimento com `greatest(0, …)` | Data futura inflava confiabilidade > 1 (code-review) | Contrato 0..1 garantido pela view |
| `/api/saude` com timeout 2 s por dependência | Evitar travar em partição de rede (code-review) | Health check do Render responde 503 em vez de pendurar |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 5 | Correções necessárias, sem scope creep |
| Scope additions | 1 | `.dockerignore` (higiene de build) |
| Deferred | 4 | Registrados abaixo e no STATE.md |

**Total impact:** Essencial; nenhuma mudança de escopo funcional.

### Auto-fixed Issues

**1. [Infra] Colisão de portas do host**
- **Found during:** Task 1 — `make up` falhou: 6379 ocupada (dubplate-redis), 5432 por Postgres nativo, 8000 respondendo 404.
- **Fix:** portas configuráveis `RAMPA_DB_PORT/REDIS_PORT/API_PORT` com padrão 55432/56379/58000; depois restritas a `127.0.0.1` (sugestão do /security-review).
- **Files:** docker-compose.yml, .env.example, nucleo/config.py
- **Verification:** `make up` healthy; `/api/saude` em :58000.

**2. [Teste] Expectativa de confiabilidade 1,5**
- **Found during:** Task 3 — `numeric(4,3)` aceita 1,5; quem recusa é `ck_relato_confiabilidade` (melhor). Expectativa corrigida.

**3. [Teste] `app.routes` no FastAPI novo**
- **Found during:** Task 3 — rotas incluídas viram `_IncludedRouter` sem `.path`; teste passou a verificar `app.openapi()["paths"]`.

**4. [Code-review] Confiabilidade > 1 com data futura** — expoente com `greatest(0, …)` + teste `test_confirmacao_no_futuro_nao_passa_de_1`.

**5. [Code-review] `/api/saude` sem timeout; teste de saúde ignorava `RAMPA_SKIP_DB`** — `asyncio.wait_for` 2 s + timeouts de socket no Redis; `skipif` no teste.

### Deferred Items

- **Migrations na subida do container** (code-review): imagem da API não roda `alembic upgrade head` → resolver em 01-03 antes do deploy Render/Neon.
- **R03** ainda diz "usuário deve estar autenticado" e coleta `descricao_opcional` (contrato: `descricao`, anônimo permitido) → Fase 2.
- **DATABASE_URL no compose** monta senha sem URL-encoding → documentado no .env.example; montar via `URL.create` se necessário.
- **`geom` na view** `relatos_publicos` (WKB) não é campo do schema `Relato` → consulta deve mapear campo a campo (Fase 4).

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Docker daemon indisponível no início | Usuário subiu o Docker Desktop; socket WSL apareceu após alguns minutos |
| `docker compose down -v -q` (flag inválida) | Repetido sem `-q`; rodada com volume limpo confirmada |
| Usuário interrompeu checagem que parava db/redis | Não verificados ao vivo após as correções: 503 em ≤ 2 s com dependência fora e `skipif` do teste de saúde (lógica simples, sem execução) |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | medium; 3 important corrigidos, 5 nits (1 aplicado, 4 deferidos) |
| /security-review | ✓ | - | 0 achados ≥ 8; sugestão de bind em 127.0.0.1 aplicada |
| /impeccable | - | - | N/A — web é só esqueleto |
| /dataviz | - | - | N/A |

Skill audit: All required skills invoked ✓

## Next Phase Readiness

**Ready:**
- `make up && make migrate && make test` como alvo de CI (01-03).
- Dockerfile da API pronto para o Render; `web/` pronto para a Vercel.
- Contrato validável (`openapi-spec-validator`) para o job de contrato.

**Concerns:**
- Migrations precisam rodar no deploy (Neon) — tratar em 01-03.
- Testes dependem de PostGIS real: CI precisa de service container PostGIS + Redis.

**Blockers:**
- None

---
*Built with PAUL Framework v1.4 · https://chrisai.cv/skool · https://youtube.com/@chris-ai-systems*
*Phase: 01-fundacao, Plan: 02*
*Completed: 2026-11-30*
