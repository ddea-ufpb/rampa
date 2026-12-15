---
phase: 02-relato
plan: 01
subsystem: auth
tags: [jwt, argon2, fastapi, cors, papeis, erros]

requires:
  - phase: 01-fundacao
    provides: tabela usuario, contrato openapi.yaml, stack local e CI
provides:
  - "POST /auth/registro e POST /auth/login conforme o contrato"
  - "nucleo.auth: usuario_opcional, usuario_atual e exigir_moderador para qualquer módulo"
  - "nucleo.erros: ErroApi e respostas {detalhe, codigo}, inclusive 422 e 500"
  - "make criar-moderador"
  - "CORS para a Vercel e localhost:5173"
affects: [02-02 envio de relato, 02-03 anônimo e limites, fase 3 moderação, telas R01]

tech-stack:
  added: [PyJWT, argon2-cffi, email-validator]
  patterns:
    - "Módulo lança ErroApi; a API converte para o schema Erro"
    - "Rota de moderador usa só exigir_moderador (papel conferido no banco); o papel do token pode estar velho"
    - "Testes de módulo montam a própria app com o router e a fixture sessao da raiz"

key-files:
  created: [nucleo/src/nucleo/auth.py, nucleo/src/nucleo/erros.py, modulos/relato/src/relato/contas.py, modulos/relato/src/relato/senhas.py, modulos/relato/src/relato/criar_moderador.py, conftest.py]
  modified: [nucleo/src/nucleo/config.py, api/src/rampa_api/main.py, modulos/relato/src/relato/router.py, arquitetura/contratos/openapi.yaml, DEPLOY.md]

key-decisions:
  - "Promover conta existente exige a senha atual dela"
  - "JWT_SECRET fica em SettingsAuth: só a API exige, migrations e CLI não"

started: 2026-12-15
completed: 2026-12-15T18:01:04-03:00
description: "Registro e login com JWT, papéis verificáveis por qualquer módulo, CLI de moderador e CORS"
type: Summary
about: "rampa"
---

# Phase 2 Plan 01: Auth + CORS Summary

**Cidadão cria conta e entra com token de 24 h, e qualquer módulo protege rotas importando só o `nucleo`. Verificado na stack local; ainda não publicado.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Registro | Pass | 5 registros simultâneos do mesmo e-mail: um 201 e quatro 409 |
| AC-2: Login | Pass | Senha errada e conta inexistente dão a mesma resposta; tempo conferido por leitura do código, não medido |
| AC-3: Papéis | Pass | 8 tipos de token inválido → 401; rebaixado → 403 com token ainda válido |
| AC-4: Erros no contrato | Pass | 422 nunca devolve a senha |
| AC-5: Moderador por CLI | Pass (alterado) | Promoção passou a exigir a senha atual |
| AC-6: CORS | Pass | Preflight real na stack local |
| AC-7: Segredo obrigatório | Pass | Container sem `JWT_SECRET` sai com código 1 |

## Verification Results

- `make test`: 109 passed. `make lint` limpo. `openapi-spec-validator`: OK.
- Fluxo por curl em `:58000`: 201, 409, 200, 401, 422 e 500. Nenhuma senha ou token nos logs.

## Deviations from Plan

| Desvio | Motivo |
|--------|--------|
| AC-5: promoção pede a senha atual | Quem registrasse antes o e-mail de um futuro moderador ganharia o papel |
| `JWT_SECRET` em `SettingsAuth` | Em `Settings`, o passo de migration do CI e o `make migrate` falhariam |
| `migrations/env.py`: `disable_existing_loggers=False` | O Alembic desligava o log de erros da app no mesmo processo |
| Middleware de erro 500 | O 500 padrão saía sem CORS e o navegador mostrava erro de CORS |

## Auto-fixed Issues

- Caractere Unicode inválido na senha ou no nome de um campo causava 500; agora 422.
- Falha interna do Argon2 aparecia como senha errada; agora 500 com log.
- A CLI segurava transação aberta enquanto esperava a senha.

## Deferred Items

- 02-03: limite de tentativas em login e registro, e teto na fila de hash.
- A API aceita o valor de desenvolvimento de `JWT_SECRET` se alguém o usar em produção. Ricardo confirmou em 2026-12-15 que cadastrou o segredo no Render; o valor não foi verificado.

## Skill Audit

| Expected | Invoked | Notes |
|----------|---------|-------|
| /security-review | Equivalente | Agente de revisão de segurança dedicado sobre o diff, não a skill; 1 achado, corrigido |
| /code-review | ✓ | 6 achados: 4 corrigidos, 2 adiados (acima) |

## Next Phase Readiness

**Ready:** 02-02 usa `usuario_opcional` e `ErroApi`; a Fase 3 usa `exigir_moderador`.
**Concerns:** telas R01–R05 esperam a base do frontend, do José.
**Blockers:** nenhum para o 02-02.
