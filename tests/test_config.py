from pathlib import Path

import pytest

from olist_funnel.config import DEFAULT_MIRROR_URL, load_settings


def test_defaults_point_at_the_project_database() -> None:
    settings = load_settings({})
    assert settings.pg_database == "olist_cohort_retention_funnel"
    assert settings.pg_database_test == "olist_cohort_retention_funnel_test"
    assert settings.pg_port == 5432
    assert settings.mirror_url == DEFAULT_MIRROR_URL


def test_conninfo_leaves_out_empty_credentials() -> None:
    settings = load_settings({"OLIST_PGHOST": "db", "OLIST_PGUSER": ""})
    assert settings.conninfo() == "host=db port=5432 dbname=olist_cohort_retention_funnel"


def test_conninfo_can_target_another_database() -> None:
    settings = load_settings({"OLIST_PGUSER": "ziyanda", "OLIST_PGPASSWORD": "pw"})
    info = settings.conninfo("other")
    assert "dbname=other" in info
    assert "user=ziyanda" in info
    assert "password=pw" in info


def test_overrides_are_applied(tmp_path: Path) -> None:
    settings = load_settings(
        {
            "OLIST_PGDATABASE": "shop",
            "OLIST_PGPORT": "5433",
            "OLIST_DATA_DIR": str(tmp_path),
            "OLIST_MIRROR_URL": "https://example.org/files/",
        }
    )
    assert settings.pg_database_test == "shop_test"
    assert settings.pg_port == 5433
    assert settings.data_dir == tmp_path.resolve()
    assert settings.mirror_url == "https://example.org/files"


def test_test_database_must_differ_from_main_database() -> None:
    with pytest.raises(ValueError):
        load_settings({"OLIST_PGDATABASE": "x", "OLIST_PGDATABASE_TEST": "x"})
