class EstuaryError(Exception):
    """Base class for every error this project raises on purpose."""

class ParseError(EstuaryError):
    """A source returned data we could not turn into a Reading."""

class UnknownSourceError(EstuaryError):
    """Someone asked for a source name that is not registered."""

class ConfigError(EstuaryError):
    """Raised when required configuration is missing or invalid."""

class FetchError(EstuaryError):
    """Raised when a source cannot fetch data after all retries."""