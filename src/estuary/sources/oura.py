"""Oura Cloud API sources: daily readiness and daily sleep."""

from datetime import UTC, datetime
from typing import Any

import httpx

from estuary.errors import ConfigError
from estuary.models import Reading
from estuary.sources.base import RawRecord
from estuary.sources.http import HttpSource
from estuary.sources.registry import register

BASE_URL = "https://api.ouraring.com"


class OuraSource(HttpSource):
    path: str
    metrics: tuple[tuple[str, str], ...]

    def __init__(
        self,
        access_token: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        super().__init__(client)
        self._access_token = access_token

    def build_headers(self) -> dict[str, str]:
        if not self._access_token:
            raise ConfigError(f"{self.name}: no Oura access token was provided")
        return {"Authorization": f"Bearer {self._access_token}"}

    def build_request(self, since: datetime) -> tuple[str, dict[str, Any]]:
        start = since.astimezone(UTC).date()
        end = datetime.now(UTC).date()
        params = {"start_date": start.isoformat(), "end_date": end.isoformat()}
        return BASE_URL + self.path, params

    def extract_records(self, payload: Any) -> list[RawRecord]:
        records: list[RawRecord] = []
        for document in payload["data"]:
            for field_name, metric in self.metrics:
                value = document[field_name]
                if value is None:
                    continue
                records.append(
                    {
                        "metric": metric,
                        "timestamp": document["timestamp"],
                        "value": value,
                    }
                )
        return records

    def parse(self, raw: RawRecord) -> Reading:
        return Reading(
            source=self.name,
            metric=raw["metric"],
            timestamp=datetime.fromisoformat(raw["timestamp"]),
            value=float(raw["value"]),
        )


@register
class OuraReadinessSource(OuraSource):
    name = "oura_readiness"
    path = "/v2/usercollection/daily_readiness"
    metrics = (
        ("score", "readiness_score"),
        ("temperature_deviation", "readiness_temperature_deviation"),
        ("temperature_trend_deviation", "readiness_temperature_trend_deviation"),
    )


@register
class OuraSleepSource(OuraSource):
    name = "oura_sleep"
    path = "/v2/usercollection/daily_sleep"
    metrics = (("score", "sleep_score"),)