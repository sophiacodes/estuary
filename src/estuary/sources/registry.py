from typing import TypeVar

from estuary.errors import UnknownSourceError
from estuary.sources.base import BaseSource

_REGISTRY: dict[str, type[BaseSource]] = {}

T = TypeVar("T", bound=BaseSource)

def register(cls: type[T]) -> type[T]:
    _REGISTRY[cls.name] = cls
    return cls

def get_source(name: str) -> BaseSource:
    try: 
        return _REGISTRY[name]()
    except KeyError:
        raise UnknownSourceError(f"No source named {name!r}") from None

def available_sources() -> list[str]:
    return sorted(_REGISTRY)