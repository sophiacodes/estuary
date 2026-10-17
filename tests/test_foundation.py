import sqlite3
from datetime import UTC, datetime

import pytest

from tributary.errors import ParseError, UnknownSourceError
from tributary.sources import BaseSource, Source, available_sources, get_source
from tributary.sources.fake import FakeSource
from tributary.store import SCHEMA, ReadingStore

# Pytest finds files named test_*.py and functions named test_*. A plain assert is all you need, and pytest 
# shows a detailed failure message if it is false.
# @pytest.fixture marks a function that supplies setup. Any test with a parameter named store automatically
#  receives a fresh ReadingStore, so tests cannot pollute each other.
# isinstance(x, Source) tests the Protocol, and issubclass(FakeSource, BaseSource) tests real inheritance.
#  Having both shows the difference between the two ideas.
# list(...) forces a generator to produce everything so you can index and count it.
# with pytest.raises(SomeError): passes only if the block raises that error, which is how you test failure paths.
# The last test defines a child class inside the test, overriding fetch_raw to return a bad date. It proves 
# that errors from parse get wrapped as ParseError. The type: ignore comment silences mypy because we skipped 
# the full signature for brevity, and you can replace it with the proper Iterator[RawRecord] annotation as an exercise.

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