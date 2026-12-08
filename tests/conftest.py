"""Shared fixtures.

Database tests load the hand-made dataset in tests/fixtures/olist_mini into a
throwaway database (OLIST_PGDATABASE_TEST), build every SQL model on it and
drop it afterwards. They are skipped when no PostgreSQL server is reachable.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

from olist_funnel import db
from olist_funnel.config import Settings, load_settings
from olist_funnel.load import build_models, load_raw

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "olist_mini"


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings()


@pytest.fixture(scope="session")
def built_db(settings: Settings) -> Iterator[psycopg.Connection]:
    """A test database with the fixture data loaded and all models built."""
    try:
        db.drop_database(settings, settings.pg_database_test)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL not reachable: {exc}")

    db.create_database(settings, settings.pg_database_test)
    conn = db.connect(settings, settings.pg_database_test)
    try:
        load_raw(conn, FIXTURE_DIR)
        build_models(conn)
        yield conn
    finally:
        conn.close()
        db.drop_database(settings, settings.pg_database_test)


def query_dict(conn: psycopg.Connection, query: str) -> list[dict[str, object]]:
    """Run a query and return rows as dicts, which keeps assertions readable."""
    columns, rows = db.fetch_all(conn, query)
    return [dict(zip(columns, row, strict=True)) for row in rows]
