.PHONY: up down migrate downgrade test lint fmt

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
