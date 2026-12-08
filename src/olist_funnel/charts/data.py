"""Read the analytics tables into pandas DataFrames shaped for each chart.

All the analysis happens in SQL. These functions only select and reshape.
"""

from __future__ import annotations

import pandas as pd
import psycopg

from olist_funnel.db import fetch_all

DELIVERY_ORDER = ["on time", "1-3 days late", "4-7 days late", "8+ days late"]


def read_frame(conn: psycopg.Connection, query: str) -> pd.DataFrame:
    columns, rows = fetch_all(conn, query)
    return pd.DataFrame(rows, columns=columns)


def load_cohort_retention(conn: psycopg.Connection) -> pd.DataFrame:
    frame = read_frame(
        conn,
        "SELECT cohort_month, month_number, cohort_size, active_customers, retention_pct "
        "FROM analytics.cohort_retention ORDER BY cohort_month, month_number",
    )
    frame["retention_pct"] = frame["retention_pct"].astype(float)
    return frame


def pivot_retention(retention: pd.DataFrame, max_month: int = 12) -> pd.DataFrame:
    """Cohort-by-month matrix (rows: cohort month, columns: months 1..max_month).

    Month 0 is always 100% and is left out so the colour scale shows the returns.
    Cohorts with no observed month 1 are dropped. Unobserved cells stay NaN.
    """
    window = retention[retention["month_number"].between(1, max_month)]
    matrix = window.pivot(index="cohort_month", columns="month_number", values="retention_pct")
    matrix = matrix.reindex(columns=range(1, max_month + 1))
    matrix.index = pd.to_datetime(matrix.index).strftime("%Y-%m")
    return matrix.dropna(how="all")


def pooled_retention_curve(retention: pd.DataFrame, max_month: int = 12) -> pd.DataFrame:
    """Retention by month offset, pooled over every cohort observed that long."""
    window = retention[retention["month_number"].between(1, max_month)]
    pooled = window.groupby("month_number")[["active_customers", "cohort_size"]].sum()
    pooled["retention_pct"] = 100 * pooled["active_customers"] / pooled["cohort_size"]
    return pooled.reset_index()


def load_funnel(conn: psycopg.Connection) -> pd.DataFrame:
    frame = read_frame(conn, "SELECT * FROM analytics.order_funnel ORDER BY stage_number")
    for column in ("pct_of_placed", "pct_of_previous"):
        frame[column] = frame[column].astype(float)
    return frame


def load_review_by_delivery(conn: psycopg.Connection) -> pd.DataFrame:
    """Positive-review rate for delivered orders, in lateness order."""
    frame = read_frame(
        conn,
        "SELECT segment AS delivery_status, orders, positive_review_pct_of_delivered "
        "AS positive_review_pct, avg_review_score, repurchase_pct_of_delivered AS repurchase_pct "
        "FROM analytics.funnel_by_segment WHERE dimension = 'delivery_status'",
    )
    frame = frame[frame["delivery_status"].isin(DELIVERY_ORDER)]
    frame["delivery_status"] = pd.Categorical(
        frame["delivery_status"], categories=DELIVERY_ORDER, ordered=True
    )
    numeric = ["positive_review_pct", "avg_review_score", "repurchase_pct"]
    frame[numeric] = frame[numeric].astype(float)
    return frame.sort_values("delivery_status").reset_index(drop=True)
