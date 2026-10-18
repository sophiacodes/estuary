"""Application settings, loaded from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from estuary.errors import ConfigError

REQUIRED = ("OURA_CLIENT_ID", "OURA_CLIENT_SECRET")


def load_env_file(path: Path) -> None:
    """Copy KEY=value lines from a .env file into os.environ."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    oura_client_id: str
    oura_client_secret: str = field(repr=False)
    database_path: Path = Path("estuary.db")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        missing = [name for name in REQUIRED if not source.get(name)]
        if missing:
            raise ConfigError(f"Missing required settings: {', '.join(missing)}")
        return cls(
            oura_client_id=source["OURA_CLIENT_ID"],
            oura_client_secret=source["OURA_CLIENT_SECRET"],
            database_path=Path(source.get("ESTUARY_DB_PATH", "estuary.db")),
        )


def get_settings(env_file: Path = Path(".env")) -> Settings:
    """Load the .env file if there is one, then build Settings."""
    load_env_file(env_file)
    return Settings.from_env()