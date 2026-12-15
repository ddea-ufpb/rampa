.PHONY: up down migrate downgrade test lint fmt criar-moderador

ALEMBIC = uv run alembic -c nucleo/alembic.ini

up:
	docker compose up -d --build --wait

down:
	docker compose down

migrate:
	$(ALEMBIC) upgrade head

downgrade:
	$(ALEMBIC) downgrade base

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

# Uso: make criar-moderador EMAIL=pessoa@example.com (a senha é pedida no terminal)
criar-moderador:
	@test -n "$(EMAIL)" || { echo "Informe EMAIL=..."; exit 1; }
	uv run python -m relato.criar_moderador --email "$(EMAIL)"
