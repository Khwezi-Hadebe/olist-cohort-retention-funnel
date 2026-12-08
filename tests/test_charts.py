"""Chart data shaping and plot smoke tests. No display is needed: plots build Figure objects."""

from datetime import date
from pathlib import Path

import pandas as pd
import psycopg
import pytest
from matplotlib.figure import Figure

from olist_funnel.charts import data, plots, theme


@pytest.fixture
def retention() -> pd.DataFrame:
    rows = [
        (date(2018, 1, 1), 0, 10, 10, 100.0),
        (date(2018, 1, 1), 1, 10, 1, 10.0),
        (date(2018, 1, 1), 2, 10, 0, 0.0),
        (date(2018, 2, 1), 0, 30, 30, 100.0),
        (date(2018, 2, 1), 1, 30, 0, 0.0),
        (date(2018, 3, 1), 0, 5, 5, 100.0),  # no month 1 observed yet
    ]
    columns = ["cohort_month", "month_number", "cohort_size", "active_customers", "retention_pct"]
    return pd.DataFrame(rows, columns=columns)


def test_pivot_drops_month_zero_and_unobserved_cohorts(retention: pd.DataFrame) -> None:
    matrix = data.pivot_retention(retention, max_month=3)
    assert list(matrix.index) == ["2018-01", "2018-02"]
    assert list(matrix.columns) == [1, 2, 3]
    assert matrix.loc["2018-01", 1] == 10.0
    assert pd.isna(matrix.loc["2018-02", 2])


def test_pooled_curve_weights_by_cohort_size(retention: pd.DataFrame) -> None:
    curve = data.pooled_retention_curve(retention)
    month_1 = curve.set_index("month_number").loc[1]
    assert month_1["retention_pct"] == pytest.approx(100 * 1 / 40)


def test_pick_font_falls_back_to_an_installed_font() -> None:
    assert theme.pick_font(("No Such Font",)) == "DejaVu Sans"


def test_every_chart_builds_and_saves(retention: pd.DataFrame, tmp_path: Path) -> None:
    theme.apply_theme()
    funnel = pd.DataFrame(
        {
            "stage_number": [1, 2, 3],
            "stage": ["placed", "delivered", "repurchased"],
            "orders": [100, 80, 2],
            "pct_of_placed": [100.0, 80.0, 2.0],
            "pct_of_previous": [None, 80.0, 2.5],
            "lost_at_step": [None, 20, 78],
        }
    )
    reviews = pd.DataFrame(
        {
            "delivery_status": data.DELIVERY_ORDER,
            "orders": [90, 4, 3, 3],
            "positive_review_pct": [80.0, 50.0, 20.0, 10.0],
        }
    )
    figures = {
        "heatmap": plots.retention_heatmap(data.pivot_retention(retention)),
        "curve": plots.retention_curve(data.pooled_retention_curve(retention)),
        "funnel": plots.funnel_chart(funnel),
        "reviews": plots.review_by_delivery_chart(reviews),
    }
    for name, fig in figures.items():
        assert isinstance(fig, Figure)
        assert fig.axes[0].get_title(loc="left")
        assert plots.save(fig, tmp_path / f"{name}.png").stat().st_size > 0


@pytest.mark.db
def test_loaders_read_the_analytics_schema(built_db: psycopg.Connection) -> None:
    assert len(data.load_funnel(built_db)) == 6
    reviews = data.load_review_by_delivery(built_db)
    assert list(reviews["delivery_status"].astype(str)) == [
        "on time",
        "1-3 days late",
        "4-7 days late",
    ]
    matrix = data.pivot_retention(data.load_cohort_retention(built_db))
    assert list(matrix.index) == ["2018-01", "2018-02"]
