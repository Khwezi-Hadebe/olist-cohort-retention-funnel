"""Staging models and quality checks, built on the fixture dataset."""

import psycopg
import pytest

from olist_funnel.quality import failed_errors, format_results, run_quality_checks
from tests.conftest import query_dict

pytestmark = pytest.mark.db


def orders_by_id(conn: psycopg.Connection) -> dict[str, dict[str, object]]:
    rows = query_dict(conn, "SELECT * FROM staging.orders")
    return {str(row["order_id"]): row for row in rows}


def test_raw_rows_are_loaded(built_db: psycopg.Connection) -> None:
    count = built_db.execute("SELECT count(*) FROM raw.order_reviews").fetchone()
    assert count == (9,)  # includes the multi-line comment and the duplicate review


def test_orders_resolve_to_the_real_customer(built_db: psycopg.Connection) -> None:
    orders = orders_by_id(built_db)
    assert len(orders) == 8
    assert {orders[o]["customer_id"] for o in ("o1", "o2", "o3")} == {"U1"}
    assert orders["o8"]["customer_region"] == "North"


def test_latest_review_wins_when_an_order_has_two(built_db: psycopg.Connection) -> None:
    assert orders_by_id(built_db)["o2"]["review_score"] == 2


def test_main_payment_is_the_largest_one(built_db: psycopg.Connection) -> None:
    assert orders_by_id(built_db)["o1"]["payment_type"] == "credit_card"


def test_category_is_translated_with_fallbacks(built_db: psycopg.Connection) -> None:
    orders = orders_by_id(built_db)
    assert orders["o1"]["main_category"] == "health_beauty"
    assert orders["o4"]["main_category"] == "categoria_sem_traducao"
    assert orders["o2"]["main_category"] == "unknown"  # product without a category
    assert orders["o8"]["main_category"] == "unknown"  # order without items


def test_canceled_orders_are_not_valid_purchases(built_db: psycopg.Connection) -> None:
    orders = orders_by_id(built_db)
    assert orders["o5"]["is_valid_purchase"] is False
    assert orders["o8"]["is_valid_purchase"] is True


def test_quality_checks_pass_on_clean_data(built_db: psycopg.Connection) -> None:
    results = run_quality_checks(built_db)
    assert failed_errors(results) == []
    warnings = {r.name: r.failing_rows for r in results if not r.passed}
    assert warnings == {"orders have at least one item": 1}
    assert "WARN" in format_results(results)
