"""Run the PDF ETL for one UTC day (Fonte API → pandas → Alvo).

Example::

    API_BASE_URL=http://localhost:8000 uv run python src/scripts/run_etl.py \\
        --date 2025-01-01

``delfos_etl`` is added to ``sys.path`` from this file’s location, so you do
not need ``PYTHONPATH`` when the repo layout matches (``src/delfos_etl``).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def _ensure_src_root_on_path() -> None:
    """Support ``python src/scripts/run_etl.py`` without ``PYTHONPATH=src``."""
    here = Path(__file__).resolve()
    for root in (here.parent.parent, here.parent.parent / "src"):
        if (root / "delfos_etl").is_dir():
            key = str(root)
            if key not in sys.path:
                sys.path.insert(0, key)
            return


_ensure_src_root_on_path()

from delfos_etl.core.config import get_alvo_db_settings  # noqa: E402
from delfos_etl.etl.pipeline import run_etl_for_partition  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run ETL for one partition day (YYYY-MM-DD).",
    )
    parser.add_argument("--date", required=True, help="UTC partition, e.g. 2025-01-01")
    args = parser.parse_args()
    api = os.environ.get("API_BASE_URL", "http://localhost:8000").strip()
    alvo_url = get_alvo_db_settings().sync_database_url()
    n = run_etl_for_partition(args.date, api, alvo_url)
    print(f"Inserted {n} Alvo row(s) for {args.date}.")


if __name__ == "__main__":
    main()
