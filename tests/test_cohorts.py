"""Cohort models on the fixture dataset, checked against hand-worked answers.

Fixture customers (valid purchases only, o5 is canceled):
  U1: Jan 5, Jan 20, Mar 10 2018  -> cohort 2018-01, active in months 0 and 2
  U2: Jan 15 2018                 -> cohort 2018-01
  U3, U4, U5: February 2018       -> cohort 2018-02
"""

from decimal import Decimal

import psycopg
import pytest

from tests.conftest import query_dict

pytestmark = pytest.mark.db


def retention(conn: psycopg.Connection, cohort: str) -> dict[int, Decimal]:
    rows = query_dict(
        conn,
        f"SELECT month_number, retention_pct FROM analytics.cohort_retention "
        f"WHERE cohort_month = '{cohort}' ORDER BY month_number",
    )
    return {int(r["month_number"]): r["retention_pct"] for r in rows}  # type: ignore[misc]


def test_canceled_orders_are_left_out(built_db: psycopg.Connection) -> None:
    ids = {r["order_id"] for r in query_dict(built_db, "SELECT * FROM analytics.customer_orders")}
    assert "o5" not in ids
    assert len(ids) == 7


def test_orders_are_numbered_per_customer(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db,
        "SELECT order_id, order_number, month_number, days_since_previous_order "
        "FROM analytics.customer_orders WHERE customer_id = 'U1' ORDER BY order_number",
    )
    assert [(r["order_id"], r["order_number"], r["month_number"]) for r in rows] == [
        ("o1", 1, 0),
        ("o2", 2, 0),
        ("o3", 3, 2),
    ]
    assert [r["days_since_previous_order"] for r in rows] == [None, 15, 49]


def test_retention_matrix_is_dense_up_to_the_last_month(built_db: psycopg.Connection) -> None:
    january = retention(built_db, "2018-01-01")
    # Analysis window ends in August 2018, so January is observed for months 0..7.
    assert list(january) == list(range(8))
    assert january[0] == Decimal("100.00")
    assert january[1] == Decimal("0.00")
    assert january[2] == Decimal("50.00")
    assert sum(january.values()) == Decimal("150.00")


def test_cohort_sizes(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db, "SELECT cohort_month::text, cohort_size FROM analytics.cohort_summary"
    )
    assert {r["cohort_month"]: r["cohort_size"] for r in rows} == {
        "2018-01-01": 2,
        "2018-02-01": 3,
    }


def test_cohort_summary_headline_numbers(built_db: psycopg.Connection) -> None:
    rows = query_dict(built_db, "SELECT * FROM analytics.cohort_summary ORDER BY cohort_month")
    january, february = rows
    assert january["m1_retention_pct"] == Decimal("0.00")
    assert january["returned_within_6m_pct"] == Decimal("50.00")
    assert february["months_observed"] == 6
    assert february["returned_within_6m_pct"] == Decimal("0.00")


def test_repeat_purchase_summary(built_db: psycopg.Connection) -> None:
    (summary,) = query_dict(built_db, "SELECT * FROM analytics.repeat_purchase_summary")
    assert summary["customers"] == 5
    assert summary["repeat_customers"] == 1
    assert summary["repeat_rate_pct"] == Decimal("20.00")
    assert summary["median_days_to_return"] == 15
