# Resultados de carga

Reproduzir: `make up && make carga-relato` (aceita `VAZAO=` e `DURACAO_S=`). Só roda contra a stack local
e apaga os dados que cria.

## POST /api/relatos com login — 2026-12-15 (plano 02-03)

Três execuções seguidas do código final, todas com a meta atingida (pelo menos 475 req/s e nenhuma perda):

| Medida | 1ª | 2ª | 3ª |
|---|---|---|---|
| Vazão média (pedida: 500 req/s) | 487 | 487 | 488 |
| Requisições / falhas | 31.852 / 0 | 31.867 / 0 | 31.973 / 0 |
| p50 / p95 / p99 (ms) | 7 / 36 / 540 | 7 / 15 / 33 | 7 / 14 / 34 |
| Respostas 202 (com a subida) | 32.540 | 32.480 | 32.837 |
| Linhas gravadas, conferidas por id | 32.540 | 32.480 | 32.837 |
| Fila e `relatos:falhas` ao fim | vazias | vazias | vazias |

A janela medida é de cerca de 65 s, depois da subida. O p99 da 1ª não se repetiu; a causa não foi investigada.

**Máquina:** AMD Ryzen 9 9900X3D (24 threads), 31 GB para o WSL2, Docker 29.8.2; API com 1 processo.
Locust, API, Redis e Postgres na mesma máquina.

**O que o número não diz:** não é a capacidade do Render gratuito, que tem muito menos CPU e acessa
Neon e Upstash pela rede. Em produção a carga não foi medida, porque gastaria a cota do Upstash.

**Rajada** (medida antes dos ajustes finais)**:** com os 500 envios disparados no mesmo instante de cada segundo, a vazão se manteve sem falhas,
com p50 de 400 ms e p95 de 520 ms (65 s, 504 req/s).
