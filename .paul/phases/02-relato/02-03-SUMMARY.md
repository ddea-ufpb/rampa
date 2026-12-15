---
phase: 02-relato
plan: 03
subsystem: protecao
tags: [turnstile, rate-limit, forca-bruta, locust, x-forwarded-for]

requires:
  - phase: 02-relato (02-02)
    provides: get_redis, enfileirar, consumidor
provides:
  - "POST /relatos sem login, com Turnstile e 5 por hora por origem"
  - "nucleo.origem.origem_visitante e nucleo.limites (Redis, com reserva em memória)"
  - "Limites em login e registro; teto na fila de hash"
  - "make carga-relato"
affects: [02-04 telas R01 a R05, fase 3 moderação, fase 6 carga de leitura]

tech-stack:
  added: [locust (dev), httpx na API]
  patterns:
    - "IP do visitante só por nucleo.origem, nunca request.client"
    - "Redis fora: relato anônimo recusa; login e registro contam na memória"

key-files:
  created: [nucleo/src/nucleo/origem.py, nucleo/src/nucleo/limites.py, modulos/relato/src/relato/captcha.py, modulos/relato/src/relato/protecao.py, carga/conferir_relato.py, carga/locustfile_relato.py, carga/RESULTADOS.md]
  modified: [modulos/relato/src/relato/envio.py, modulos/relato/src/relato/senhas.py, api/entrypoint.sh, api/src/rampa_api/main.py, arquitetura/contratos/openapi.yaml, DEPLOY.md]

key-decisions:
  - "Visitante = 3º valor da direita de X-Forwarded-For, medido no Render; substitui 'o último'"
  - "60 relatos por hora por conta (aprovado pelo usuário em 2026-12-15)"

started: 2026-12-15
completed: 2026-12-15T20:38:20-03:00
description: "Relato anônimo com captcha e limite por origem, login protegido contra força bruta e 500 req/s medidos sem perda"
type: Summary
about: "rampa"
---

# Phase 2 Plan 03: Relato anônimo e limites Summary

**Relato sem login aceito com Turnstile e 5 por hora por origem; login e registro com limites que resistem a rajada. Carga local de 487 req/s sem perda.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Origem confiável | Pass | Posição medida em produção com header forjado (PR #11) |
| AC-2: Relato anônimo | Pass | Local com a Cloudflare real e chave de teste; widget só no 02-04 |
| AC-3: Limite anônimo | Pass, alterado | Exatamente 5 de 20 simultâneos. Relato com login passou a ter limite: 60 por hora por conta |
| AC-4: Falha fechada | Pass | Prazo conferido com Redis fora; Cloudflare travada testada com prazo reduzido |
| AC-5: Força bruta | Pass | 4.000 tentativas em conta bloqueada: todas 429 |
| AC-6: Fila de hash | Pass | |
| AC-7: Privacidade | Pass | Chaves com HMAC |
| AC-8: Carga | Pass | Três execuções, ver carga/RESULTADOS.md |

## Verification Results

- 203 testes, lint e contrato OK.
- Ataque local: 30 clientes em laço de login numa origem; os 29 logins da vítima em outra origem funcionaram (pior 118 ms).
- Segredo do Turnstile em produção: conferir após o deploy.

## Deviations from Plan

| Desvio | Motivo |
|--------|--------|
| Com Redis fora, login e registro contam na memória | Uma rajada podia esgotar as conexões e desligar o limite |
| Até 6 logins ou registros simultâneos por origem | Uma origem ocupava a fila de hash e derrubava o login de todos |
| 30 captchas e 150 logins por 15 min por origem | Cota do Upstash e chamadas à Cloudflare |
| 60 relatos por hora por conta | Registro sem captcha nem confirmação de e-mail |
| `redirect_slashes=False` | Sem confiar nos headers do proxy, o redirecionamento sairia em http:// |
| Teste do limitador em modulos/relato/tests | Usa a fixture de Redis que existe lá |

## Deferred Items

- Contagens em memória zeram quando a API reinicia e valem por processo.
- Registro responde 409 para e-mail já cadastrado (limitado a 20 por hora por origem).
- Capacidade do Render não medida.

## Skill Audit

| Expected | Invoked | Notes |
|----------|---------|-------|
| /security-review | Equivalente | Agente de revisão dedicado, não a skill; 5 achados: 4 corrigidos, 1 decidido pelo usuário |
| /code-review | ✓ | 9 achados, todos tratados |

## Next Phase Readiness

**Ready:** API completa para as telas R01 a R05.
**Blockers:** 02-04 depende da base do frontend (José). A Fase 3 pode começar pelo backend.
