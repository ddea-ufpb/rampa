---
phase: 02-relato
plan: 02
subsystem: ingestao
tags: [redis-streams, concorrencia, idempotencia, fastapi, lifespan]

requires:
  - phase: 02-relato (02-01)
    provides: usuario_opcional, usuario_atual, ErroApi
provides:
  - "POST /relatos com login: 202 só depois de enfileirar"
  - "Consumidor no processo da API: cada 202 vira uma linha pendente"
  - "GET /relatos/meus"
  - "nucleo.fila.get_redis, para os limites do 02-03"
affects: [02-03 anônimo e limites, fase 3 moderação, telas R03 a R05]

tech-stack:
  added: [Redis Streams]
  patterns:
    - "Confirmar a mensagem só depois do commit; INSERT idempotente por id"
    - "Erro transitório espera e repete; erro permanente isola só a mensagem defeituosa"
    - "Log do consumidor leva só id da mensagem e tipo do erro"

key-files:
  created: [nucleo/src/nucleo/fila.py, modulos/relato/src/relato/envio.py, modulos/relato/src/relato/consumidor.py, modulos/relato/src/relato/historico.py]
  modified: [api/src/rampa_api/main.py, nucleo/src/nucleo/db.py, arquitetura/contratos/openapi.yaml, CONTRATOS.md, DEPLOY.md]

key-decisions:
  - "C1 passa a ser a tabela relato com status pendente; o stream é interno ao relato"
  - "Leitura bloqueante de 30 s, com pausa própria se o servidor ignorar BLOCK"

started: 2026-12-15
completed: 2026-12-15T18:26:56-03:00
description: "Relato logado entra na fila com 202, é gravado como pendente sem perda nem duplicata e aparece em Meus relatos"
type: Summary
about: "rampa"
---

# Phase 2 Plan 02: Envio de relato Summary

**Todo relato aceito com 202 vira uma linha `pendente`, mesmo com a API derrubada no meio. Verificado na stack local; o comportamento no Upstash depende do teste pós-deploy.**

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Envio logado | Pass | `data_envio` é a hora do envio |
| AC-2: Recusas | Pass | 17 payloads fora do contrato → 422, nada na fila |
| AC-3: Sem perda | Pass | API morta com 2.056 mensagens na fila: 2.042 confirmadas, 2.042 gravadas em 61,7 s |
| AC-4: Sem duplicata | Pass | Dois consumidores com as mesmas 300 mensagens |
| AC-5: Mensagem defeituosa | Pass | Vai para `relatos:falhas`; log sem descrição nem autor |
| AC-6: Meus relatos | Pass | |
| AC-7: Redis fora | Pass | 503 em menos de 3 s |
| AC-8: Cota | Pass | Contado em teste com tempo em escala reduzida, com e sem BLOCK |

## Verification Results

- 146 testes, lint e contrato OK.
- Carga local: 5.000 envios a 1.235 req/s, p95 61 ms. Medição oficial com Locust fica para o 02-03.

## Deviations from Plan

| Desvio | Motivo |
|--------|--------|
| `nucleo/db.py` com `hide_parameters` | Erro de banco levava e-mail, hash e id do autor para o log |
| Limite de 30 s por gravação | Conexão travada pararia a fila por tempo indefinido |
| Pool de Redis que espera conexão livre | O pool comum recusaria envios acima de 100 simultâneos |
| `/api/saude` reaproveita a conexão Redis | Abrir conexão a cada checagem pode gastar a cota |

## Deferred Items

- Sem chave de idempotência: repetir após 503 pode criar dois relatos.
- `relatos:falhas` guarda só cerca de 1.000 itens.
- Suporte do Upstash a streams e BLOCK: conferir em produção.

## Skill Audit

| Expected | Invoked | Notes |
|----------|---------|-------|
| /security-review | Equivalente | Agente de revisão dedicado sobre o diff, não a skill; 1 achado baixo, corrigido |
| /code-review | ✓ | 4 achados: 1 corrigido, 2 resolvidos por documentação, 1 parcialmente improcedente (PING não é cobrado) |

## Next Phase Readiness

**Ready:** 02-03 reutiliza `get_redis` e o ponto de recusa do envio anônimo em `envio.enfileirar`.
**Blockers:** nenhum para o 02-03.
