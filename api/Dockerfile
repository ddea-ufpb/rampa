FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/app/.venv

COPY pyproject.toml uv.lock .python-version ./
COPY nucleo ./nucleo
COPY api ./api
COPY modulos ./modulos
COPY --chmod=755 api/entrypoint.sh /app/entrypoint.sh

RUN uv sync --frozen --no-dev --package rampa-api

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["/app/entrypoint.sh"]
