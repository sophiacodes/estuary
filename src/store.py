import sqlite3
from collections.abc import Iterable
from typing import Self

from tributary.models import Reading

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    metric TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    value REAL NOT NULL,
    UNIQUE (source, metric, timestamp, value)
);
"""


class ReadingStore:
    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path)
        self._conn.executescript(SCHEMA)

    def add_many(self, readings: Iterable[Reading]) -> int:
        before = self._conn.total_changes
        self._conn.executemany(
            "INSERT OR IGNORE INTO readings (source, metric, timestamp, value) "
            "VALUES (?, ?, ?, ?)",
            [(r.source, r.metric, r.timestamp.isoformat(), r.value) for r in readings],
        )
        self._conn.commit()
        return self._conn.total_changes - before

    def count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM readings").fetchone()
        return int(row[0])

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()