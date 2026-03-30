FROM python:3.12-slim-bookworm

WORKDIR /app

RUN mkdir -p /app/.dagster_home

ENV PYTHONPATH=/app/src
ENV DAGSTER_HOME=/app/.dagster_home
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock README.md ./
COPY alembic.ini ./
COPY alembic ./alembic
COPY alembic_alvo.ini ./
COPY alembic_alvo ./alembic_alvo
COPY src ./src

ENV UV_NO_DEV=1

RUN uv sync --frozen --no-dev
