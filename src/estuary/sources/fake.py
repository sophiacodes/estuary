from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

from estuary.models import Reading
from estuary.sources.base import BaseSource, RawRecord
from estuary.sources.registry import register

START = datetime(2026, 1, 1, tzinfo=UTC)

@register
class FakeSource(BaseSource):
    name = "fake"

    def fetch_raw(self, since: datetime) -> Iterator[RawRecord]:
        for i in range(5):
            when = START + timedelta(hours=i)
            yield {"ts": when.isoformat(), "temp": 20.0 + i}

    def parse(self, raw: RawRecord) -> Reading:
        return Reading(
            source=self.name,
            metric="temperature",
            timestamp=datetime.fromisoformat(raw["ts"]),
            value=float(raw["temp"]),
        )