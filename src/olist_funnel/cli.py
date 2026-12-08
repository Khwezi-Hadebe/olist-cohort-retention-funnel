"""Command line entry point: `uv run olist <command>`.

Commands run in pipeline order: download -> load -> build -> check.
"""

from __future__ import annotations

import argparse
import sys

from olist_funnel import db
from olist_funnel.config import load_settings
from olist_funnel.download import download_all
from olist_funnel.load import build_models, load_raw
from olist_funnel.quality import failed_errors, format_results, run_quality_checks


def cmd_config() -> int:
    """Print the resolved settings (password hidden) so setup problems are easy to spot."""
    settings = load_settings()
    print(f"database : {settings.pg_database} on {settings.pg_host}:{settings.pg_port}")
    print(f"test db  : {settings.pg_database_test}")
    print(f"data dir : {settings.data_dir}")
    print(f"mirror   : {settings.mirror_url}")
    return 0


def cmd_download() -> int:
    settings = load_settings()
    print(f"Downloading Olist CSVs to {settings.data_dir}")
    download_all(settings.data_dir, settings.mirror_url)
    return 0


def cmd_load() -> int:
    settings = load_settings()
    if db.create_database(settings, settings.pg_database):
        print(f"Created database {settings.pg_database}")
    with db.connect(settings) as conn:
        counts = load_raw(conn, settings.data_dir)
    for table, rows in counts.items():
        print(f"  raw.{table:<22} {rows:>9,} rows")
    return 0


def cmd_build() -> int:
    settings = load_settings()
    with db.connect(settings) as conn:
        for name in build_models(conn):
            print(f"  built {name}")
    return 0


def cmd_check() -> int:
    settings = load_settings()
    with db.connect(settings) as conn:
        results = run_quality_checks(conn)
    print(format_results(results))
    errors = failed_errors(results)
    if errors:
        print(f"\n{len(errors)} error-level check(s) failed.", file=sys.stderr)
        return 1
    return 0


COMMANDS = {
    "config": cmd_config,
    "download": cmd_download,
    "load": cmd_load,
    "build": cmd_build,
    "check": cmd_check,
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="olist", description=__doc__)
    parser.add_argument("command", choices=list(COMMANDS))
    args = parser.parse_args(argv)
    sys.exit(COMMANDS[args.command]())


if __name__ == "__main__":
    main()
