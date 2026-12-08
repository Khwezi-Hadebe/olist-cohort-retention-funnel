"""Load the raw CSVs into PostgreSQL with COPY, then build the SQL models on top."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import psycopg
from psycopg import sql

from olist_funnel.config import SQL_DIR
from olist_funnel.datasets import RAW_FILES, RawFile
from olist_funnel.db import run_sql_file

RAW_SCHEMA_FILE = SQL_DIR / "raw" / "00_create_raw_tables.sql"
MODELS_DIR = SQL_DIR / "models"
COPY_CHUNK_SIZE = 1 << 20


def model_files(models_dir: Path = MODELS_DIR) -> list[Path]:
    """SQL model files in build order (their names start with a sortable number)."""
    return sorted(models_dir.glob("[0-9][0-9]_*.sql"))


def copy_csv(conn: psycopg.Connection, path: Path, table: str) -> int:
    """Stream one CSV into raw.<table>. Returns the number of rows loaded."""
    statement = sql.SQL("COPY raw.{} FROM STDIN WITH (FORMAT csv, HEADER true)").format(
        sql.Identifier(table)
    )
    with conn.cursor() as cursor:
        with cursor.copy(statement) as copy, path.open("rb") as handle:
            while chunk := handle.read(COPY_CHUNK_SIZE):
                copy.write(chunk)
        return cursor.rowcount


def load_raw(
    conn: psycopg.Connection, data_dir: Path, files: Iterable[RawFile] = RAW_FILES
) -> dict[str, int]:
    """Recreate the raw schema and load every CSV in one transaction."""
    files = list(files)
    missing = [f.filename for f in files if not (data_dir / f.filename).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing in {data_dir}: {', '.join(missing)}. Run `make download`."
        )

    counts: dict[str, int] = {}
    with conn.transaction():
        run_sql_file(conn, RAW_SCHEMA_FILE)
        for raw_file in files:
            counts[raw_file.table] = copy_csv(conn, data_dir / raw_file.filename, raw_file.table)
    return counts


def build_models(conn: psycopg.Connection, files: Iterable[Path] | None = None) -> list[str]:
    """Run each model file in order, in one transaction. Returns the file names run."""
    paths = list(files) if files is not None else model_files()
    with conn.transaction():
        for path in paths:
            run_sql_file(conn, path)
    return [path.name for path in paths]
