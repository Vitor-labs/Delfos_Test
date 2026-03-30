# Delfos

Python **3.12+**, **uv**, **Ruff**, **mypy**, PostgreSQL **Fonte** + **Alvo**, the **Fonte HTTP API**, and a separate **ETL / Dagster** application.

## Layout (two applications under `src/`)

```text
src/delfos_api/           # Fonte FastAPI service only (no ETL / Alvo ORM)
├── core/                 # app entry, Fonte-focused config, security, logging
├── infrastructure/db/    # async SQLAlchemy Fonte schema + COPY helpers
└── modules/              # health, telemetry

src/delfos_etl/           # batch pipeline + Dagster (no FastAPI)
├── core/config.py        # Alvo + Fonte DSNs for Dagster resources / CLI
├── etl/                  # extract (HTTP) → transform (pandas) → load (Alvo)
├── dagster_defs/
└── infrastructure/db/alvo/
```

**Rule:** seed scripts and ETL talk to **Fonte only via HTTP**. Only **`delfos_api`** loads Fonte PostgreSQL credentials for request handling. **`delfos_etl`** writes **Alvo** and may hold a Fonte DSN **only as a Dagster resource** (extract still uses the API). Fonte / Alvo **Alembic** lines target each app’s metadata separately.

### High-throughput I/O (writes / reads)

- **Writes:** `POST /internal/seed` and `POST /internal/bulk` load rows with **PostgreSQL COPY** in configurable batches (`TELEMETRY_COPY_BATCH_SIZE`, default 2048), inside a **single transaction** per request (seed with `force` runs `DELETE` + COPY batches). No per-row `session.add()` or commit-per-row.
- **Reads (ETL-friendly):**
  - `GET /data/stream` — **NDJSON** (`application/x-ndjson`) with **server-side chunked** ORM streaming (`yield_per` / `stream_scalars`) so memory stays bounded.
  - `GET /data/page` — **keyset** pagination on `timestamp` (no `OFFSET`), with `after` + `limit` (capped by `TELEMETRY_PAGE_MAX_LIMIT`).
- **Compression:** `GZipMiddleware` is enabled for responses over 1KB (helps large JSON pages when not streaming).

Bulk ingest is capped per request by `TELEMETRY_BULK_MAX_ROWS` (default 5000); split larger loads into multiple POSTs. Staging tables / queue workers are optional next steps for extreme scale.

## Prerequisites

- [uv](https://docs.astral.sh/uv/)
- Docker / Docker Compose (optional)

## Tooling

```bash
uv sync
uv run ruff check src alembic alembic_alvo
uv run ruff format src alembic alembic_alvo
uv run mypy src
```

Use `PYTHONPATH=src` for local Alembic / uvicorn (set automatically in Docker via `PYTHONPATH=/app/src`).

### Docker troubleshooting

- **`fonte_seed` exits with code 2** — Usually Python could not open the seed script (wrong path or **stale image**). After moving scripts under `src/scripts/`, rebuild: `docker compose build --no-cache` then `docker compose up -d --remove-orphans`. Check logs: `docker compose logs fonte_seed`.
- **Dagster UI does not load** — The `dagster` service waits until `fonte_seed` finishes successfully. If seed fails, the Dagster container may stay `Created` and never listen on port 3000; fix seed first, then `docker compose up -d dagster`. If seed is OK but the UI still won’t connect, check `docker compose logs dagster`: `dagster dev` needs the **`dagster-webserver`** dependency (declared in `pyproject.toml`). Rebuild the image after dependency changes: `docker compose build --no-cache`. The image sets **`DAGSTER_HOME=/app/.dagster_home`** (writable) for the webserver and daemon.

## Step 1 — Fonte API + seed via HTTP

### Seed window (UTC)

- **Start (inclusive):** `2025-01-01T00:00:00+00:00`
- **End (exclusive):** `2025-01-11T00:00:00+00:00` → **14400** rows (1-minute spacing)

Seeding is **idempotent** at the API: if `data` already has rows, `POST /internal/seed` skips unless `"force": true`.

### Docker Compose

```bash
docker compose build
docker compose up -d postgres_fonte postgres_alvo fonte_migrate alvo_migrate api fonte_seed
```

Add **`dagster`** when you want the orchestration UI (after Fonte is seeded and Alvo is migrated):

```bash
docker compose up -d dagster
```

Dagster UI: `http://localhost:${DAGSTER_PORT:-3000}` (`dagster dev` loads `delfos_etl.dagster_defs.definitions`).

Order:

1. **`fonte_migrate`** — Fonte schema: `alembic upgrade head`, exit.
2. **`alvo_migrate`** — Alvo schema: `alembic -c alembic_alvo.ini upgrade head`, exit.
3. **`api`** — FastAPI (`delfos_api.core.main:app`), waits for Fonte migrate + healthy Postgres.
4. **`fonte_seed`** — `src/scripts/seed_fonte.py` calls `POST http://api:8000/internal/seed` (no DB URL).
5. **`dagster`** (optional) — waits for both migrates, healthy API, and completed seed; runs `dagster dev` with Fonte API + both DSNs for resources.

API: `http://localhost:${API_PORT:-8000}`

Examples:

```http
GET /health
GET /data?start=2025-01-01T00:00:00Z&end=2025-01-01T01:00:00Z&variable=wind_speed&variable=power
GET /data/page?start=...&end=...&limit=1000&after=2025-01-01T00:30:00Z&variable=power
GET /data/stream?start=...&end=...&variable=wind_speed
POST /internal/bulk   {"rows":[{"timestamp":"2025-01-01T00:00:00Z","wind_speed":1.0,"power":2.0,"ambient_temprature":3.0}]}
```

### Local dev (no API container)

Terminal 1 — databases:

```bash
docker compose up -d postgres_fonte postgres_alvo
```

Terminal 2 — migrate Fonte + Alvo, API, then seed over HTTP:

```bash
cp .env.example .env    # optional
export PYTHONPATH=src
uv run alembic upgrade head
uv run alembic -c alembic_alvo.ini upgrade head
uv run uvicorn delfos_api.core.main:app --reload --host 0.0.0.0 --port 8000
```

Terminal 3:

```bash
API_BASE_URL=http://localhost:8000 uv run python src/scripts/seed_fonte.py
```

Reseed (truncate + insert) via API:

```bash
API_BASE_URL=http://localhost:8000 uv run python src/scripts/seed_fonte.py --force
```

Optional: set `INTERNAL_SEED_TOKEN` in `.env` and export it before running the seed script; send the same value in header `X-Internal-Token` (the CLI reads `INTERNAL_SEED_TOKEN` from the environment).

## ETL (Fonte API → pandas → Alvo)

- **Extract:** HTTP only — `GET /data` on the Fonte API for `wind_speed` and `power` for one UTC calendar day.
- **Transform:** pandas resamples to **10-minute** buckets and computes **mean, min, max, std** per signal; output is melted to `(timestamp, signal_name, value)` aligned with Alvo `signal.name` rows.
- **Load:** SQLAlchemy (sync / psycopg) deletes existing Alvo `data` rows in `[day, day+1)` then bulk-inserts the partition (idempotent re-run).

One-shot CLI (host Postgres URLs in `.env` / environment):

```bash
API_BASE_URL=http://localhost:8000 uv run python src/scripts/run_etl.py --date 2025-01-01
```

### Dagster (daily partition + schedule)

Definitions live in `src/delfos_etl/dagster_defs/`: resources **`fonte_api`**, **`fonte_postgres`** (PDF requirement; extract does not query it), **`alvo_db`**, partitioned asset **`daily_fonte_to_alvo`**, job **`daily_etl_job`**, and schedule **`daily_etl_schedule`** (`0 7 * * *` UTC).

```bash
export PYTHONPATH=src
API_BASE_URL=http://localhost:8000 uv run dagster dev -m delfos_etl.dagster_defs.definitions
```

In the UI, materialize a partition (e.g. `2025-01-01`) after Fonte has data for that day and Alvo migrations have created `signal` + `data`.

## Step Zero — databases only

```bash
docker compose up -d postgres_fonte postgres_alvo
docker compose ps
```

- Fonte: `localhost:${FONT_PG_PORT:-5433}`
- Alvo: `localhost:${TARGET_PG_PORT:-5434}`
