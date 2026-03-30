"""ORM table definitions (import for side effects on ``Base.metadata``)."""

from delfos_api.infrastructure.db.models.telemetry import TelemetryMinute

__all__ = ["TelemetryMinute"]
