from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

from estuary.models import Reading
from estuary.sources.base import BaseSource, RawRecord
from estuary.sources.registry import register

# START is a module level constant. Uppercase is the naming convention for constants.
# tzinfo=UTC attaches the UTC timezone so the datetime is aware.
# @register runs your registry function on the class the moment it is defined. That one 
# line is the entire integration step.
# class FakeSource(BaseSource): inherits everything, including the finished fetch method.
# name = "fake" is a class attribute, shared by all instances.
# range(5) produces 0 through 4. timedelta(hours=i) is a duration, and adding it to a d
# atetime shifts the time.
# .isoformat() turns a datetime into a string like 2026-01-01T00:00:00+00:00. We deliberately
#  emit strings, because real APIs send text, and that makes parse do realistic work.
# datetime.fromisoformat(...) reverses it. float(...) converts the value to a float.
# Notice what is absent: no fetch method. The child wrote only the two parts that are unique to it.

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