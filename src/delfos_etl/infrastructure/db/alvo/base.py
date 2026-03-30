"""Declarative base isolated from Fonte so Alvo has its own Alembic metadata."""

from sqlalchemy.orm import DeclarativeBase


class AlvoBase(DeclarativeBase):
    """SQLAlchemy base for Alvo-only tables."""
