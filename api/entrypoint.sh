#!/bin/sh
# Aplica as migrations e só então sobe a API. Falha de migration impede a subida (ADR-0005).
# Sem `set -x`: as URLs de banco contêm senha.
set -eu

alembic -c nucleo/alembic.ini upgrade head

# Sem --forwarded-allow-ips='*': o uvicorn pegaria o IP mais à esquerda, que o cliente forja.
# A origem do visitante é lida em nucleo/origem.py.
exec uvicorn rampa_api.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}"
