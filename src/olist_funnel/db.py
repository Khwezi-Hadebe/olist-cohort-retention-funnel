"""Thin helpers around psycopg: create the database, run SQL files, fetch rows."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql

from olist_funnel.config import Settings


def connect(settings: Settings, database: str | None = None) -> psycopg.Connection:
    """Open a connection to the project database (or another one by name)."""
    return psycopg.connect(settings.conninfo(database))


def database_exists(settings: Settings, name: str) -> bool:
    with connect(settings, "postgres") as conn:
        row = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
    return row is not None


def create_database(settings: Settings, name: str) -> bool:
    """Create the database if it is missing. Returns True when it was created."""
    if database_exists(settings, name):
        return False
    with connect(settings, "postgres") as conn:
        conn.autocommit = True
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    return True


def drop_database(settings: Settings, name: str) -> None:
    with connect(settings, "postgres") as conn:
        conn.autocommit = True
        conn.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
        )


def run_sql_file(conn: psycopg.Connection, path: Path) -> None:
    """Execute every statement in a .sql file (no parameters, so several are allowed)."""
    conn.execute(path.read_text(encoding="utf-8"))


def fetch_all(conn: psycopg.Connection, query: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Run a query and return (column names, rows)."""
    cursor = conn.execute(query)
    columns = [column.name for column in cursor.description or []]
    return columns, cursor.fetchall()
