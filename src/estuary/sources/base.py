from abc import ABC, abstractmethod
from collections.abc import Iterator
from datetime import datetime
from typing import Any, Protocol, TypeAlias, runtime_checkable

from estuary.errors import ParseError
from estuary.models import Reading

RawRecord: TypeAlias = dict[str, Any]

@runtime_checkable
class Source(Protocol): 
    name: str

    def fetch(self, since: datetime) -> Iterator[Reading]: ...


class BaseSource(ABC):
    name: str

    @abstractmethod
    def fetch_raw(self, since: datetime) -> Iterator[RawRecord]:
        """Yield raw records from the underlying system."""

    @abstractmethod
    def parse(self, raw: RawRecord)-> Reading:
        """Convert one raw record into a Reading."""

    def fetch(self, since: datetime) -> Iterator[Reading]:
        for raw in self.fetch_raw(since):
            try: 
                reading = self.parse(raw)
            except (KeyError, ValueError, TypeError) as exc:
                raise ParseError(f"{self.name}: could not parse {raw!r}") from exc
            if reading.timestamp >= since:
                yield reading