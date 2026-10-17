from estuary.sources import fake
from estuary.sources.base import BaseSource, Source
from estuary.sources.registry import available_sources, get_source, register

# __init__.py runs when the package is first imported. Importing fake here is what executes
#  its @register line, so the fake source is registered as soon as anyone imports tributary.sources.
# __all__ lists the public names. It documents the package’s public face, and it also tells 
# ruff that the fake import is intentional and not unused.
# Every future integration gets one more import line here.

__all__ = ["BaseSource", "Source", "available_sources", "fake", "get_source", "register"]