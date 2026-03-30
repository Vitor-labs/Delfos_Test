"""Minimal logging setup (structured-friendly root config)."""

import logging
import sys


def configure_logging() -> None:
    """Configure the root logger once (idempotent for reload workers)."""
    root = logging.getLogger()
    if root.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"),
    )
    root.addHandler(handler)
    root.setLevel(logging.INFO)
