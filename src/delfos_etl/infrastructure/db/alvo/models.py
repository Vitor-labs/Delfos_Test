"""Alvo schema: ``signal`` and ``data`` (PDF test spec)."""

from datetime import datetime

from sqlalchemy import DateTime, Double, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from delfos_etl.infrastructure.db.alvo.base import AlvoBase


class Signal(AlvoBase):
    """Named metric / aggregation channel."""

    __tablename__ = "signal"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)

    data_rows: Mapped[list["AlvoDataRow"]] = relationship(
        "AlvoDataRow",
        back_populates="signal",
    )


class AlvoDataRow(AlvoBase):
    """One aggregated value at a timestamp for a signal (PDF table ``data``)."""

    __tablename__ = "data"
    __table_args__ = (
        UniqueConstraint(
            "timestamp",
            "signal_id",
            name="uq_data_timestamp_signal",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    signal_id: Mapped[int] = mapped_column(
        ForeignKey("signal.id", ondelete="CASCADE"),
        nullable=False,
    )
    value: Mapped[float] = mapped_column(Double, nullable=False)

    signal: Mapped[Signal] = relationship("Signal", back_populates="data_rows")
