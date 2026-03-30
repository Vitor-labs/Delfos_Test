"""Trigger Fonte seeding through the API (no direct database access).

The API applies migrations via Alembic separately; this script only calls
``POST /internal/seed`` so clients (including ETL later) never talk to Fonte
PostgreSQL directly.

Examples::

    export PYTHONPATH=src
    API_BASE_URL=http://localhost:8000 uv run python scripts/seed_fonte.py
    API_BASE_URL=http://api:8000 uv run python scripts/seed_fonte.py --force
"""

from __future__ import annotations

import argparse
import os
import sys

import httpx


def run(*, base_url: str, force: bool) -> int:
    """POST to the internal seed endpoint and print the server message."""
    url = base_url.rstrip("/") + "/internal/seed"
    headers: dict[str, str] = {}

    if token := os.environ.get("INTERNAL_SEED_TOKEN", "").strip():
        headers["X-Internal-Token"] = token
    payload = {"force": force}

    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=120.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"Seed request failed: {exc}", file=sys.stderr)
        if isinstance(exc, httpx.HTTPStatusError):
            print(exc.response.text, file=sys.stderr)
        return 1
    body = response.json()
    print(body.get("message", body))
    return 0


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Seed Fonte via HTTP (calls POST /internal/seed).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ask the API to truncate and reseed.",
    )
    args = parser.parse_args()
    base_url = os.environ.get("API_BASE_URL", "http://localhost:8000").strip()
    raise SystemExit(run(base_url=base_url, force=args.force))


if __name__ == "__main__":
    main()
