import sqlite3
from datetime import UTC, datetime, timedelta, timezone

import pytest

from estuary.errors import ParseError, UnknownSourceError
from estuary.models import Reading
from estuary.sources import BaseSource, Source, available_sources, get_source
from estuary.sources.fake import FakeSource
from estuary.store import SCHEMA, ReadingStore

EPOCH = datetime(2026, 1, 1, tzinfo=UTC)

@pytest.fixture
def store() -> ReadingStore:
    return ReadingStore()


def test_fake_source_satisfies_protocol() -> None:
    assert isinstance(FakeSource(), Source)


def test_fake_source_inherits_base() -> None:
    assert issubclass(FakeSource, BaseSource)


def test_since_filters_old_readings() -> None:
    readings = list(FakeSource().fetch(EPOCH))
    later = list(FakeSource().fetch(readings[2].timestamp))
    assert len(readings) == 5
    assert len(later) == 3


def test_store_is_idempotent(store: ReadingStore) -> None:
    readings = list(FakeSource().fetch(EPOCH))
    assert store.add_many(readings) == 5
    assert store.add_many(readings) == 0
    assert store.count() == 5


def test_database_enforces_unique_constraint() -> None:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    sql = "INSERT INTO readings (source, metric, timestamp, value) VALUES (?, ?, ?, ?)"
    row = ("fake", "temperature", EPOCH.isoformat(), 20.0)
    conn.execute(sql, row)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql, row)


def test_registry_lookup() -> None:
    assert "fake" in available_sources()
    assert isinstance(get_source("fake"), FakeSource)


def test_unknown_source_raises() -> None:
    with pytest.raises(UnknownSourceError):
        get_source("does_not_exist")


def test_bad_record_raises_parse_error() -> None:
    class BrokenSource(FakeSource):
        def fetch_raw(self, since: datetime):  # type: ignore[no-untyped-def]
            yield {"ts": "not a date", "temp": 1.0}

    with pytest.raises(ParseError):
        list(BrokenSource().fetch(EPOCH))

def test_timestamp_normalised_to_utc() -> None:
    plus_two = timezone(timedelta(hours=2))
    reading = Reading("x", "temp", datetime(2026, 1, 1, 2, 0, tzinfo=plus_two), 1.0)
    assert reading.timestamp == datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    assert reading.timestamp.utcoffset() == timedelta(0)