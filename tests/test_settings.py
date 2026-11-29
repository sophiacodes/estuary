from pathlib import Path

import pytest

from estuary.errors import ConfigError
from estuary.settings import Settings


def test_from_env_reads_values() -> None:
    settings = Settings.from_env({"OURA_ACCESS_TOKEN": "abc"})
    assert settings.oura_access_token == "abc"
    assert settings.oura_client_id is None
    assert settings.database_path == Path("estuary.db")


def test_missing_token_raises() -> None:
    with pytest.raises(ConfigError, match="OURA_ACCESS_TOKEN"):
        Settings.from_env({})


def test_repr_hides_secrets() -> None:
    settings = Settings.from_env(
        {"OURA_ACCESS_TOKEN": "tok3n", "OURA_CLIENT_SECRET": "hunter2"}
    )
    text = repr(settings)
    assert "tok3n" not in text
    assert "hunter2" not in text