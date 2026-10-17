from estuary.errors import UnknownSourceError
from estuary.sources.base import BaseSource

_REGISTRY: dict[str, type[BaseSource]] = {}

def register[T: BaseSource](cls: type[T]) -> type[T]:
    _REGISTRY[cls.name] = cls
    return cls

def get_source(name: str) -> BaseSource:
    try: 
        return _REGISTRY[name]()
    except KeyError:
        raise UnknownSourceError(f"No source named {name!r}") from None

def available_sources() -> list[str]:
    return sorted(_REGISTRY)