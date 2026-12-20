"""Common result types used by IRIS diagnostic modules."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Status(str, Enum):
    """Normalized status of a diagnostic operation."""

    OK = "ok"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(slots=True)
class DiagnosticResult:
    """A single, serializable diagnostic result."""

    module: str
    status: Status
    summary: str
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        """Convert the result to JSON-compatible primitive values."""
        return {
            "module": self.module,
            "status": self.status.value,
            "summary": self.summary,
            "details": self.details,
            "error": self.error,
            "timestamp": self.timestamp.isoformat(),
        }
