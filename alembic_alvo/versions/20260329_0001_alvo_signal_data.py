"""Alvo signal + data tables and ETL signal seed.

Revision ID: 20260329_0001
Revises:
Create Date: 2026-03-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260329_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SIGNAL_NAMES = (
    "wind_speed_mean",
    "wind_speed_min",
    "wind_speed_max",
    "wind_speed_std",
    "power_mean",
    "power_min",
    "power_max",
    "power_std",
)


def upgrade() -> None:
    op.create_table(
        "signal",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name=op.f("uq_signal_name")),
    )
    op.create_table(
        "data",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("signal_id", sa.Integer(), nullable=False),
        sa.Column("value", sa.Double(), nullable=False),
        sa.ForeignKeyConstraint(
            ["signal_id"],
            ["signal.id"],
            name=op.f("fk_data_signal_id_signal"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "timestamp",
            "signal_id",
            name=op.f("uq_data_timestamp_signal"),
        ),
    )
    signal = sa.table("signal", sa.column("name", sa.String))
    op.bulk_insert(signal, [{"name": n} for n in _SIGNAL_NAMES])


def downgrade() -> None:
    op.drop_table("data")
    op.drop_table("signal")
