"""Shared plumbing for sources that read JSON over HTTP."""

import logging
import time
from abc import abstractmethod
from collections.abc import Iterator
from datetime import datetime
from typing import Any

import httpx

from estuary.errors import FetchError, ParseError
from estuary.sources.base import BaseSource, RawRecord

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


class HttpSource(BaseSource):
    timeout: float = 10.0
    max_attempts: int = 3
    backoff_seconds: float = 0.5

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client if client is not None else httpx.Client(timeout=self.timeout)

    @abstractmethod
    def build_request(self, since: datetime) -> tuple[str, dict[str, Any]]:
        """Return the URL and query parameters for this fetch."""

    @abstractmethod
    def extract_records(self, payload: Any) -> list[RawRecord]:
        """Pull the list of raw records out of the decoded JSON."""

    def build_headers(self) -> dict[str, str]:
        """Return extra headers for every request. Children may override this."""
        return {}

    def fetch_raw(self, since: datetime) -> Iterator[RawRecord]:
        url, params = self.build_request(since)
        payload = self._get_json(url, params)
        try:
            records = self.extract_records(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise ParseError(f"{self.name}: unexpected response shape") from exc
        yield from records

    def _get_json(self, url: str, params: dict[str, Any]) -> Any:
        headers = self.build_headers()
        last_problem = "no attempt was made"
        for attempt in range(1, self.max_attempts + 1):
            logger.info("%s: GET %s (attempt %d of %d)", self.name, url, attempt, self.max_attempts)
            try:
                response = self._client.get(url, params=params, headers=headers)
            except httpx.TransportError as exc:
                last_problem = f"network error: {exc}"
            else:
                if response.status_code in RETRY_STATUS_CODES:
                    last_problem = f"HTTP {response.status_code}"
                elif response.is_success:
                    return self._decode(response)
                elif response.status_code == 401:
                    raise FetchError(
                        f"{self.name}: HTTP 401, credentials were rejected or have expired"
                    )
                else:
                    raise FetchError(f"{self.name}: HTTP {response.status_code} from {url}")
            if attempt < self.max_attempts:
                delay = self.backoff_seconds * 2 ** (attempt - 1)
                logger.warning("%s: %s, retrying in %.1fs", self.name, last_problem, delay)
                time.sleep(delay)
        raise FetchError(
            f"{self.name}: gave up after {self.max_attempts} attempts ({last_problem})"
        )

    def _decode(self, response: httpx.Response) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            raise ParseError(f"{self.name}: response was not valid JSON") from exc