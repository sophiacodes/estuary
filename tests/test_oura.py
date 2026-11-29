import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from estuary.errors import ConfigError, FetchError, ParseError
from estuary.sources.oura import OuraReadinessSource, OuraSleepSource, OuraSource

FIXTURES = Path(__file__).parent / "fixtures"
EARLY = datetime(2026, 11, 1, tzinfo=UTC)
Handler = Callable[[httpx.Request], httpx.Response]


def load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / name).read_text(encoding="utf8"))
    return data


def make_source(
    handler: Handler,
    cls: type[OuraSource] = OuraReadinessSource,
    token: str | None = "testtoken",
) -> OuraSource:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    source = cls(access_token=token, client=client)
    source.backoff_seconds = 0
    return source


def test_readiness_gives_three_metrics_per_day() -> None:
    payload = load("oura_daily_readiness.json")
    source = make_source(lambda request: httpx.Response(200, json=payload))
    readings = list(source.fetch(EARLY))
    assert len(readings) == 9
    assert {r.metric for r in readings} == {
        "readiness_score",
        "readiness_temperature_deviation",
        "readiness_temperature_trend_deviation",
    }
    first = readings[0]
    assert first.source == "oura_readiness"
    assert first.metric == "readiness_score"
    assert first.value == 80.0
    assert first.timestamp == datetime(2026, 11, 22, tzinfo=UTC)


def test_negative_decimals_survive() -> None:
    payload = load("oura_daily_readiness.json")
    source = make_source(lambda request: httpx.Response(200, json=payload))
    values = [
        r.value
        for r in source.fetch(EARLY)
        if r.metric == "readiness_temperature_deviation"
    ]
    assert values == [0.35, 0.2, -0.15]


def test_since_filters_older_days() -> None:
    payload = load("oura_daily_readiness.json")
    source = make_source(lambda request: httpx.Response(200, json=payload))
    since = datetime(2026, 11, 23, tzinfo=UTC)
    readings = list(source.fetch(since))
    assert len(readings) == 6
    assert all(r.timestamp >= since for r in readings)


def test_sleep_gives_one_metric_per_day() -> None:
    payload = load("oura_daily_sleep.json")
    source = make_source(
        lambda request: httpx.Response(200, json=payload), cls=OuraSleepSource
    )
    readings = list(source.fetch(EARLY))
    assert {r.metric for r in readings} == {"sleep_score"}
    assert [r.value for r in readings] == [90.0, 82.0, 68.0]


def test_request_has_token_path_and_start_date() -> None:
    payload = load("oura_daily_readiness.json")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=payload)

    source = make_source(handler)
    list(source.fetch(datetime(2026, 11, 23, tzinfo=UTC)))
    request = seen[0]
    assert request.headers["Authorization"] == "Bearer testtoken"
    assert request.url.path == "/v2/usercollection/daily_readiness"
    assert request.url.params["start_date"] == "2026-11-23"
    assert "end_date" in request.url.params


def test_null_value_is_skipped() -> None:
    payload = load("oura_daily_readiness.json")
    payload["data"][0]["temperature_deviation"] = None
    source = make_source(lambda request: httpx.Response(200, json=payload))
    assert len(list(source.fetch(EARLY))) == 8


def test_malformed_payload_raises_parse_error() -> None:
    source = make_source(lambda request: httpx.Response(200, json={"unexpected": []}))
    with pytest.raises(ParseError):
        list(source.fetch(EARLY))


def test_server_error_recovers_on_retry() -> None:
    payload = load("oura_daily_readiness.json")
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503)
        return httpx.Response(200, json=payload)

    source = make_source(handler)
    assert len(list(source.fetch(EARLY))) == 9
    assert calls == 2


def test_server_error_that_never_recovers_raises_fetch_error() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(500)

    source = make_source(handler)
    with pytest.raises(FetchError):
        list(source.fetch(EARLY))
    assert calls == source.max_attempts


def test_unauthorized_fails_at_once_without_retry() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(401)

    source = make_source(handler)
    with pytest.raises(FetchError, match="401"):
        list(source.fetch(EARLY))
    assert calls == 1


def test_missing_token_raises_before_any_request() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={})

    source = make_source(handler, token=None)
    with pytest.raises(ConfigError):
        list(source.fetch(EARLY))
    assert calls == 0