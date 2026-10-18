from pathlib import Path

import pytest

from estuary.errors import ConfigError
from estuary.settings import Settings


def test_from_env_reads_values() -> None:
    settings = Settings.from_env(
        {"OURA_CLIENT_ID": "abc", "OURA_CLIENT_SECRET": "hunter2"}
    )
    assert settings.oura_client_id == "abc"
    assert settings.database_path == Path("estuary.db")


def test_missing_secret_raises() -> None:
    with pytest.raises(ConfigError, match="OURA_CLIENT_SECRET"):
        Settings.from_env({"OURA_CLIENT_ID": "abc"})


def test_repr_hides_secret() -> None:
    settings = Settings.from_env(
        {"OURA_CLIENT_ID": "abc", "OURA_CLIENT_SECRET": "hunter2"}
    )
    assert "hunter2" not in repr(settings)