"""Create Fonte `data` telemetry table.

Revision ID: 20260328_0001
Revises:
Create Date: 2026-03-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260328_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "data",
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wind_speed", sa.Double(), nullable=False),
        sa.Column("power", sa.Double(), nullable=False),
        sa.Column("ambient_temprature", sa.Double(), nullable=False),
        sa.PrimaryKeyConstraint("timestamp"),
    )


def downgrade() -> None:
    op.drop_table("data")
