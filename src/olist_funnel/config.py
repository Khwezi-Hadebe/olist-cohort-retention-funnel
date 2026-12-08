"""Project settings, read once from environment variables (and an optional .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"

DEFAULT_MIRROR_URL = (
    "https://raw.githubusercontent.com/spdrio/"
    "Brazilian-E-Commerce-Public-Dataset-by-Olist/master/files"
)


@dataclass(frozen=True)
class Settings:
    """Connection details and paths used by every command."""

    pg_host: str
    pg_port: int
    pg_database: str
    pg_user: str
    pg_password: str
    pg_database_test: str
    data_dir: Path
    mirror_url: str

    def conninfo(self, database: str | None = None) -> str:
        """Return a libpq connection string, optionally for a different database."""
        parts = {
            "host": self.pg_host,
            "port": str(self.pg_port),
            "dbname": database or self.pg_database,
            "user": self.pg_user,
            "password": self.pg_password,
        }
        return " ".join(f"{key}={value}" for key, value in parts.items() if value)


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """Build Settings from `env` (defaults to os.environ after loading .env)."""
    if env is None:
        load_dotenv(PROJECT_ROOT / ".env")
        env = dict(os.environ)

    database = env.get("OLIST_PGDATABASE") or "olist_cohort_retention_funnel"
    test_database = env.get("OLIST_PGDATABASE_TEST") or f"{database}_test"
    if test_database == database:
        raise ValueError("OLIST_PGDATABASE_TEST must differ from OLIST_PGDATABASE")

    data_dir = Path(env.get("OLIST_DATA_DIR") or PROJECT_ROOT / "data" / "raw")
    return Settings(
        pg_host=env.get("OLIST_PGHOST") or "localhost",
        pg_port=int(env.get("OLIST_PGPORT") or 5432),
        pg_database=database,
        pg_user=env.get("OLIST_PGUSER", ""),
        pg_password=env.get("OLIST_PGPASSWORD", ""),
        pg_database_test=test_database,
        data_dir=data_dir.resolve(),
        mirror_url=(env.get("OLIST_MIRROR_URL") or DEFAULT_MIRROR_URL).rstrip("/"),
    )
