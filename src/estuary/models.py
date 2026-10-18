from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class Reading:
    source: str
    metric: str
    timestamp: datetime
    value: float

    def __post_init__(self) -> None:
        if self.timestamp.utcoffset() is None:
            raise ValueError(f"timestamp must be timezone aware: {self.timestamp!r}")
        object.__setattr__(self, "timestamp", self.timestamp.astimezone(UTC))