"""Order funnel models on the fixture dataset, checked against hand-worked answers.

o1 delivered on time, 5 stars, U1 bought again 15 days later    -> reaches stage 6
o2 delivered 3 days late, 2 stars (its older 4-star review is replaced)
o3 delivered on time, 4 stars, no later purchase
o4 delivered on time, 5 stars, the follow-up order o5 was canceled
o5 canceled after approval
o6 delivered 4 days late, 1 star
o7 shipped, not yet delivered
o8 created, never approved
"""

from decimal import Decimal

import psycopg
import pytest

from tests.conftest import query_dict

pytestmark = pytest.mark.db


def test_funnel_counts_per_stage(built_db: psycopg.Connection) -> None:
    rows = query_dict(built_db, "SELECT stage, orders FROM analytics.order_funnel")
    assert [(r["stage"], r["orders"]) for r in rows] == [
        ("placed", 8),
        ("approved", 7),
        ("shipped", 6),
        ("delivered", 5),
        ("positive review", 3),
        ("repurchased", 1),
    ]


def test_funnel_conversion_and_losses(built_db: psycopg.Connection) -> None:
    rows = {r["stage"]: r for r in query_dict(built_db, "SELECT * FROM analytics.order_funnel")}
    assert rows["placed"]["pct_of_previous"] is None
    assert rows["delivered"]["pct_of_placed"] == Decimal("62.50")
    assert rows["positive review"]["pct_of_previous"] == Decimal("60.00")
    assert rows["positive review"]["lost_at_step"] == 2


def test_repurchase_ignores_canceled_follow_ups(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db, "SELECT order_id FROM analytics.order_funnel_flags WHERE is_repurchased"
    )
    assert sorted(r["order_id"] for r in rows) == ["o1", "o2"]


def test_delivery_status_buckets(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db, "SELECT order_id, delivery_status, days_late FROM analytics.order_funnel_flags"
    )
    by_id = {r["order_id"]: (r["delivery_status"], r["days_late"]) for r in rows}
    assert by_id["o1"] == ("on time", -8)
    assert by_id["o2"] == ("1-3 days late", 3)
    assert by_id["o6"] == ("4-7 days late", 4)
    assert by_id["o7"] == ("not delivered", None)


def test_segments_cover_every_order_once_per_dimension(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db,
        "SELECT dimension, sum(orders) AS orders FROM analytics.funnel_by_segment GROUP BY 1",
    )
    assert {r["dimension"]: r["orders"] for r in rows} == {
        "customer_region": 8,
        "payment_type": 8,
        "main_category": 8,
        "delivery_status": 8,
    }


def test_late_deliveries_get_worse_reviews(built_db: psycopg.Connection) -> None:
    rows = query_dict(
        built_db,
        "SELECT segment, positive_review_pct_of_delivered AS pct FROM analytics.funnel_by_segment "
        "WHERE dimension = 'delivery_status'",
    )
    pct = {r["segment"]: r["pct"] for r in rows}
    assert pct["on time"] == Decimal("100.00")
    assert pct["1-3 days late"] == Decimal("0.00")
    assert pct["not delivered"] is None
