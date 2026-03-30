# Delfos

Take-home data pipeline: **Fonte** and **Alvo** Postgres, a **FastAPI** service on Fonte, **ETL** (httpx → pandas → SQLAlchemy into Alvo), and **Dagster** for daily partitions.

- **`src/delfos_api`** — app, Fonte DB, telemetry routes  
- **`src/delfos_etl`** — ETL package, Alvo models, Dagster definitions  

Only the API process uses Fonte DB credentials. Seeds and ETL hit Fonte over HTTP.

## Run with Docker

```bash
uv sync
cp .env.example .env    # optional
docker compose build
docker compose up -d --remove-orphans
```

- API: `http://localhost:8000`  
- Dagster: `http://localhost:3000`  
- Postgres: Fonte `5433`, Alvo `5434` (defaults)

Compose runs migrations, starts the API, seeds Fonte (`POST /internal/seed`), then Dagster. If you set `INTERNAL_SEED_TOKEN` in `.env`, Compose passes it into `api` and `fonte_seed`—keep them the same.

Check failures with `docker compose logs <service>`.

**ETL in Docker** (one shot; not part of default `up`):

```bash
docker compose --profile etl up -d alvo_etl
ETL_PARTITION_DATE=2025-01-10 docker compose --profile etl up -d alvo_etl   # other day
```

**Dagster:** open the UI → asset `daily_fonte_to_alvo` → materialize a day between `2025-01-01` and `2025-01-10` (seed window).

If something is broken after changing deps or layouts: `docker compose build --no-cache`. Dagster needs `dagster-webserver` (already in `pyproject.toml`).

## Run without Docker (API on the machine)

```bash
docker compose up -d postgres_fonte postgres_alvo
export PYTHONPATH=src
uv run alembic upgrade head
uv run alembic -c alembic_alvo.ini upgrade head
uv run uvicorn delfos_api.core.main:app --reload --host 0.0.0.0 --port 8000
```

```bash
API_BASE_URL=http://localhost:8000 uv run python src/scripts/seed_fonte.py
API_BASE_URL=http://localhost:8000 uv run python src/scripts/run_etl.py --date 2025-01-01
```

Use `.env` with `FONT_PG_*` / `TARGET_PG_*` pointing at `localhost` and the published ports.

Dagster locally:

```bash
export PYTHONPATH=src
API_BASE_URL=http://localhost:8000 uv run dagster dev -m delfos_etl.dagster_defs.definitions
```

## Dev tooling

```bash
uv run ruff check src alembic alembic_alvo && uv run ruff format src alembic alembic_alvo
uv run mypy src
```

## Assignment (`teste_data_eng-1.pdf`)

Built for that brief: two DBs, Fonte behind FastAPI, synthetic **random** minute data for **10 days** (UTC **2025-01-01** through **2025-01-10** inclusive, **14400** rows; generation stops before `2025-01-11T00:00Z`), ETL with **httpx** + **pandas** aggregates + **SQLAlchemy** into Alvo, **Dagster** with Fonte DB + Alvo resources, daily asset, job and schedule. Submit via **GitHub** (or whatever they ask for).

Useful API shape: `GET /data?start=&end=` and repeat `variable=` for metrics. There are also `/data/page`, `/data/stream`, and internal seed/bulk routes—see `telemetry/router.py`.
