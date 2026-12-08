"""Command line entry point: `uv run olist <command>`."""

from __future__ import annotations

import argparse

from olist_funnel.config import load_settings


def cmd_config() -> None:
    """Print the resolved settings (password hidden) so setup problems are easy to spot."""
    settings = load_settings()
    print(f"database : {settings.pg_database} on {settings.pg_host}:{settings.pg_port}")
    print(f"test db  : {settings.pg_database_test}")
    print(f"data dir : {settings.data_dir}")
    print(f"mirror   : {settings.mirror_url}")


COMMANDS = {
    "config": cmd_config,
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="olist", description=__doc__)
    parser.add_argument("command", choices=sorted(COMMANDS))
    args = parser.parse_args(argv)
    COMMANDS[args.command]()


if __name__ == "__main__":
    main()
