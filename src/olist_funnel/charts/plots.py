"""The four charts in the notebook. Each takes a prepared DataFrame and returns a Figure."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, PercentFormatter

from olist_funnel.charts import theme


def _subtitle(fig: Figure, text: str) -> None:
    fig.text(0.0, -0.02, text, color=theme.TEXT_SECONDARY, fontsize=9.5, ha="left", va="top")


def retention_heatmap(matrix: pd.DataFrame) -> Figure:
    """Cohort rows by month-offset columns, coloured by retention %."""
    fig = Figure(figsize=(10, 6.4))
    ax = fig.subplots()
    values = np.ma.masked_invalid(matrix.to_numpy(dtype=float))
    cmap = theme.SEQUENTIAL.with_extremes(bad=theme.PANEL)  # months not observed yet
    image = ax.imshow(values, cmap=cmap, aspect="auto", vmin=0)

    ax.set_xticks(range(matrix.shape[1]), [str(c) for c in matrix.columns])
    ax.set_yticks(range(matrix.shape[0]), list(matrix.index))
    ax.set_xlabel("Months after first purchase")
    ax.set_ylabel("Cohort (month of first purchase)")
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    # 2px surface gaps between cells.
    ax.set_xticks(np.arange(-0.5, matrix.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, matrix.shape[0]), minor=True)
    ax.grid(which="minor", color=theme.SURFACE, linewidth=2)
    ax.tick_params(which="minor", length=0)

    bar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.02)
    bar.outline.set_visible(False)
    bar.ax.yaxis.set_major_formatter(PercentFormatter(decimals=1))
    bar.set_label("Customers active that month", color=theme.TEXT_SECONDARY)

    ax.set_title("Monthly retention by acquisition cohort")
    _subtitle(fig, "Pale mint cells are months not yet observed. Month 0 (always 100%) is omitted.")
    return fig


def retention_curve(curve: pd.DataFrame) -> Figure:
    """Pooled retention by month offset, with month 1 called out."""
    fig = Figure(figsize=(10, 4.6))
    ax = fig.subplots()
    ax.plot(
        curve["month_number"],
        curve["retention_pct"],
        color=theme.DATA,
        marker="o",
        markersize=8,
        markeredgecolor=theme.SURFACE,
        markeredgewidth=2,
    )
    first = curve.iloc[0]
    ax.scatter(
        [first["month_number"]],
        [first["retention_pct"]],
        s=110,
        color=theme.ACCENT,
        zorder=3,
        edgecolor=theme.SURFACE,
        linewidth=2,
    )
    ax.annotate(
        f"{first['retention_pct']:.2f}% buy again\nthe month after",
        (first["month_number"], first["retention_pct"]),
        xytext=(14, 4),
        textcoords="offset points",
        color=theme.TEXT_PRIMARY,
        fontsize=10,
    )
    ax.set_xticks(curve["month_number"])
    ax.set_ylim(0, max(curve["retention_pct"].max() * 1.35, 0.1))
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=1))
    ax.set_xlabel("Months after first purchase")
    ax.grid(axis="x", visible=False)
    ax.set_title("Fewer than 1 in 200 customers come back the next month")
    _subtitle(fig, "Pooled over every cohort from Jan 2017 observed for at least that many months.")
    return fig


def funnel_chart(funnel: pd.DataFrame) -> Figure:
    """Horizontal funnel; the step that loses the most orders is in the accent colour."""
    fig = Figure(figsize=(10, 4.8))
    ax = fig.subplots()
    stages = funnel.iloc[::-1]
    # Repurchase always loses the most, so highlight the biggest loss before it.
    biggest_loss = funnel["lost_at_step"].iloc[:-1].astype(float).idxmax()
    colours = [theme.ACCENT if i == biggest_loss else theme.DATA for i in stages.index]
    ax.barh(stages["stage"], stages["orders"], color=colours, height=0.62)

    top = float(funnel["orders"].max())
    for y, (_, row) in enumerate(stages.iterrows()):
        label = f"{int(row['orders']):,}  ({row['pct_of_placed']:.1f}%)"
        ax.text(row["orders"] + top * 0.01, y, label, va="center", color=theme.TEXT_PRIMARY)
    ax.set_xlim(0, top * 1.22)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}k"))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Orders")

    loss_row = funnel.loc[biggest_loss]
    previous = funnel.loc[biggest_loss - 1, "stage"]
    ax.set_title("Most orders are lost after delivery, not before it")
    _subtitle(
        fig,
        f"Largest step loss before repurchase: {previous} to {loss_row['stage']}, "
        f"{int(loss_row['lost_at_step']):,} orders. Orders placed Jan 2017 to early Jun 2018.",
    )
    return fig


def review_by_delivery_chart(reviews: pd.DataFrame) -> Figure:
    """Share of delivered orders rated 4 or 5 stars, by how late they arrived."""
    fig = Figure(figsize=(10, 4.6))
    ax = fig.subplots()
    labels = [str(s) for s in reviews["delivery_status"]]
    colours = [theme.DATA if s == "on time" else theme.DATA_MUTED for s in labels]
    colours[-1] = theme.ACCENT
    bars = ax.bar(labels, reviews["positive_review_pct"], color=colours, width=0.6)
    for bar, (_, row) in zip(bars, reviews.iterrows(), strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.5,
            f"{row['positive_review_pct']:.0f}%\n{int(row['orders']):,} orders",
            ha="center",
            va="bottom",
            color=theme.TEXT_PRIMARY,
            fontsize=10,
        )
    ax.set_ylim(0, 110)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Rated 4 or 5 stars")
    ax.set_title("A late parcel turns a happy customer into an unhappy one")
    _subtitle(fig, "Delivered orders only, by days after the estimated delivery date.")
    return fig


def save(fig: Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    return path
