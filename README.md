# Olist Cohort Retention and Funnel Analysis

I built monthly retention cohorts and an order funnel for about 99,000 orders from Olist, a Brazilian e-commerce marketplace. All the analysis is plain PostgreSQL SQL (CTEs, window functions, `GROUPING SETS`). A small Python layer downloads and loads the data, and a short Jupyter notebook draws the charts.

![Order funnel](docs/charts/order_funnel.png)

## The problem

Online retailers spend a lot to win a first order, but the profit usually comes from the second and third. So I wanted to answer two questions:

1. **Retention:** of the customers who first bought in a given month, how many came back later?
2. **Funnel:** between checkout and a happy customer who buys again, where do orders drop out, and why?

### Why it matters in South Africa

South African online retail is growing fast (Takealot, Checkers Sixty60, Mr D, and Amazon since 2024), and the market looks a lot like Brazil's. Demand is concentrated in one economic hub (Gauteng here, São Paulo there), and customers in outlying provinces wait longer for couriers. I couldn't find a public South African order-level dataset with delivery dates and reviews, so I used Olist. It is the closest public stand-in, and the SQL carries over directly to any shop's order table. The retention and delivery patterns below are the kind of thing I would check first for a local retailer.

## What I found

All numbers come from `make findings` (`sql/analysis/findings.sql`). Cohorts run from January 2017 to August 2018. The funnel covers orders placed from January 2017 to 2 June 2018, so every order has a full 90 days in which a repeat purchase could show up.

**1. Almost nobody comes back.** Of 94,697 customers, 2,054 (2.2%) ever placed a second order on a later day. For repeat buyers, the median gap before the second order is 74 days. On average 0.48% of a cohort buys again the month after their first purchase, and after that it levels off at about 0.2% a month. For Olist, nearly all revenue in this period came from first orders.

![Retention curve](docs/charts/retention_curve.png)

**2. Cohorts don't get better over time.** Between 1.4% and 2.3% of each 2017 cohort came back within six months, with no upward trend. The November 2017 Black Friday cohort was the largest (7,190 customers), but only 1.6% of them came back within six months. That is below the 1.8% to 2.3% of the May to September 2017 cohorts, so the discount shoppers mostly didn't return.

![Retention heatmap](docs/charts/retention_heatmap.png)

**3. The funnel leaks after delivery, not before it.** Of 80,447 orders, 96.9% were delivered. Only 2,520 were lost between checkout and the doorstep. The big drop comes next: 17,565 delivered orders (22.5%) got a 1 to 3 star review. Only 946 orders (1.2%) made it all the way to a positive review followed by a repurchase within 90 days.

| Stage           | Orders | % of placed | % of previous step |
|-----------------|-------:|------------:|-------------------:|
| placed          | 80,447 |       100.0 |                    |
| approved        | 80,380 |        99.9 |               99.9 |
| shipped         | 78,945 |        98.1 |               98.2 |
| delivered       | 77,927 |        96.9 |               98.7 |
| positive review | 60,362 |        75.0 |               77.5 |
| repurchased     |    946 |         1.2 |                1.6 |

**4. Late delivery is the clearest driver of bad reviews.** 82% of on-time orders were rated 4 or 5 stars. For orders more than a week late, that falls to 11%. Late orders are only 7.5% of deliveries but make up 25% of the delivered orders that didn't get a positive review. On-time orders were also somewhat more likely to lead to a repeat purchase (1.5% against 1.0% to 1.2%), though repurchase is so rare that the gap is small in absolute terms.

![Review by delivery](docs/charts/review_by_delivery.png)

**5. Distance shows up in the data.** In the Northeast region, 14.5% of deliveries were late, compared with 6.7% in the Southeast (where São Paulo is). The Northeast also has the lowest share of positive reviews (71.8% against 78.2%). Bags and accessories (2.9%) and bed, bath and table (2.3%) have the highest repurchase rates among categories with at least 1,000 orders.

**What I would recommend:** put retention effort into delivery promises before discounts. Setting realistic estimated delivery dates for far-away regions is cheap, and it moves the one stage of the funnel that is clearly losing customers. A 90-day "come back" message for the categories people already re-buy is the next thing I would test.

## Architecture

```mermaid
flowchart LR
    A[GitHub mirror of the<br/>Kaggle Olist CSVs] -->|olist download<br/>SHA-256 verified| B[data/raw/*.csv]
    B -->|olist load<br/>COPY| C[(raw schema)]
    C -->|10_staging.sql| D[(staging schema<br/>one row per order)]
    D -->|20 to 40 *.sql| E[(analytics schema<br/>cohorts and funnel)]
    D -->|90_quality_checks.sql| Q[quality_checks view<br/>olist check]
    E -->|findings.sql via psql| F[Answers in the terminal]
    E -->|pandas| G[Jupyter notebook]
    G --> H[docs/charts/*.png]
```

The Python code only moves data and runs SQL files, in order. Everything analytical is in `sql/`, so the same models could run under dbt or another scheduler without changes.

| Layer       | Files                                  | Contents                                                                |
|-------------|----------------------------------------|-------------------------------------------------------------------------|
| `raw`       | `sql/raw/00_create_raw_tables.sql`     | The eight CSVs as loaded, typed, with source column names               |
| `staging`   | `sql/models/10_staging.sql`            | `staging.orders`: one clean row per order with customer, region, payment, category and review |
| `analytics` | `sql/models/20_analysis_window.sql`    | The analysis window (one row, so the dates live in one place)           |
|             | `sql/models/30_cohorts.sql`            | `customer_orders`, `cohort_retention` (dense matrix), `cohort_summary`, `repeat_purchase_summary` |
|             | `sql/models/40_funnel.sql`             | `order_funnel_flags`, `order_funnel`, `funnel_by_segment`               |
| checks      | `sql/models/90_quality_checks.sql`     | `staging.quality_checks`: error rules stop the pipeline, warn rules report known quirks |

### Definitions I chose

- **Customer:** `customer_unique_id`, the real person. Olist gives every order a new `customer_id`, so using that would make retention look like zero.
- **Valid purchase:** any order that isn't `canceled` or `unavailable`.
- **Cohort:** the month of a customer's first valid purchase. Orders from 2016 still count as history, so nobody who bought in 2016 gets counted as new in 2017.
- **Repeat purchase:** a valid order on a *later calendar day*. Two orders on the same day are usually one basket split by the seller, not a return visit.
- **Funnel:** Olist has no web sessions or cart data, so the funnel starts at the placed order (the end of checkout). Stages add up: an order only counts at a stage if it passed every stage before it. Later evidence fills in missing timestamps. For example, a delivered order with no approval time still counts as approved.
- **On time:** delivered on or before the estimated delivery date.

### SQL techniques used

- Window functions: `ROW_NUMBER`, `LAG`, `MIN() OVER` with a named `WINDOW`, `FIRST_VALUE`, `RANK`, `sum() OVER ()`.
- `DISTINCT ON` to pick one review per order (the latest) and one main payment per order (the largest).
- `generate_series` to build a dense cohort-by-month grid, so months with no returns show as 0 rather than going missing.
- `LEFT JOIN LATERAL ... LIMIT 1` with an index, to find each order's next purchase. My first version used a correlated `EXISTS` and took minutes; this one takes under a second.
- `GROUPING SETS` and `GROUPING()` to work out four segment breakdowns in one pass.
- `count(*) FILTER (WHERE ...)` and `percentile_cont` for the summary tables.

## Tech stack

- **PostgreSQL 17** (tested on Postgres.app). Needs PostgreSQL 13 or newer for `DROP DATABASE ... WITH (FORCE)`.
- **Python 3.12** with uv: psycopg 3, httpx, python-dotenv.
- **Jupyter, pandas and matplotlib** for the notebook.
- **pytest and ruff** for tests, linting and formatting.

## Running it locally

Requirements: [uv](https://docs.astral.sh/uv/) and a running local PostgreSQL server. No accounts or credentials are needed.

```bash
# 1. Install Python 3.12 dependencies into .venv (pinned in pyproject.toml / uv.lock)
make setup

# 2. Optional: only if your Postgres is not on localhost:5432 as your OS user
cp .env.example .env    # then edit OLIST_PGHOST / OLIST_PGUSER / OLIST_PGPASSWORD
make config             # shows what will be used

# 3. Download (about 65 MB), load, build and check. Takes about 15 seconds after the download.
make pipeline

# 4. See the answers and refresh the charts
make findings
make charts             # or `make lab` to open the notebook in JupyterLab

# 5. Tests and lint
make test
make lint
```

`make help` lists every command. The steps of `make pipeline` can also be run one at a time: `make download`, `make load`, `make build`, `make check`.

**SQL only:** once the data is loaded, the models are plain SQL files. You can rebuild and query them without Python:

```bash
for f in sql/models/*.sql; do psql -d olist_cohort_retention_funnel -f "$f"; done
psql -d olist_cohort_retention_funnel -f sql/analysis/findings.sql
```

### Databases this project creates

| Database                              | Created by    | Purpose                                                      |
|---------------------------------------|---------------|--------------------------------------------------------------|
| `olist_cohort_retention_funnel`       | `make load`   | The real data. `raw`, `staging` and `analytics` schemas are rebuilt on every run |
| `olist_cohort_retention_funnel_test`  | `make test`   | Created, loaded with the fixture data and dropped by the tests |

To remove everything: `dropdb olist_cohort_retention_funnel` and `rm -rf data/raw`.

## Data

The [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) is licensed CC BY-NC-SA 4.0. It has about 99,000 orders from September 2016 to October 2018, with customers, items, payments, reviews, products and sellers. Kaggle needs a login to download, so `make download` fetches the same eight CSVs from a [public GitHub mirror](https://github.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist) and checks each file against a SHA-256 hash pinned in `src/olist_funnel/datasets.py`. If the mirror ever changes, the download fails rather than quietly changing the results. The CSVs are git-ignored.

Known quirks, reported by `make check` rather than hidden:

| Quirk                                         | Rows | How the models handle it                         |
|-----------------------------------------------|-----:|--------------------------------------------------|
| Orders with no items (mostly canceled)        |  775 | Category `unknown`; they still count as placed    |
| Carrier pickup timestamp before purchase      |  166 | Kept; only the dates are odd, not the order       |
| Delivered orders with no delivery date        |    8 | Counted as delivered; delivery status `delivery date missing` |
| Orders with more than one review              |  555 | The most recently answered review is kept         |
| Order with no payment record                  |    1 | Payment type `unknown`                            |

This mirror has the 100,000-row version of the reviews file. Kaggle's current version has slightly fewer rows, so review counts may differ a little if you use the Kaggle download.

## Tests

`make test` runs 33 tests in about 3 seconds:

- **SQL models** (`tests/test_staging.py`, `test_cohorts.py`, `test_funnel.py`): a hand-built dataset of 8 orders and 5 customers in `tests/fixtures/olist_mini/` is loaded into a throwaway database. Every model is built on it, and the results are checked against answers I worked out by hand: retention 50% in month 2 for the January cohort, funnel counts 8, 7, 6, 5, 3, 1, a canceled follow-up that doesn't count as a repurchase, a duplicate review, and a multi-line review comment. These tests skip automatically if PostgreSQL is not running.
- **Download** (`test_download.py`): checksum checks and skipping files that are already downloaded, using a mocked HTTP client, so no network is needed.
- **Config and charts**: settings parsing, data reshaping for the charts, and a smoke test that builds and saves every chart.

## Project structure

```
sql/
  raw/00_create_raw_tables.sql    raw tables, typed
  models/                         staging, analysis window, cohorts, funnel, quality checks (run in order)
  analysis/findings.sql           the queries behind the "What I found" section
src/olist_funnel/
  config.py                       settings from env / .env
  datasets.py                     the eight files, their tables and checksums
  download.py                     checksum-verified download
  db.py, load.py                  connection helpers, COPY loader, model runner
  quality.py                      reads the quality_checks view
  cli.py                          `olist config|download|load|build|check`
  charts/                         theme tokens, chart data loaders, plot functions
notebooks/cohort_funnel_charts.ipynb
tests/                            unit tests and SQL tests on fixture data
docs/charts/                      chart PNGs used in this README
```

## Limitations

- The funnel starts at the placed order. There is no session, cart or checkout-page data, so I can't measure abandoned carts. With event data, the same `FILTER`/`LAG` pattern would extend the funnel upwards.
- Olist is a marketplace, so many repeat customers probably came back through a different storefront and never show up as Olist repeats. Low retention is partly how the data is collected.
- Correlation only: late orders get worse reviews, but I haven't controlled for things like seller, product size or region together.

## Next steps

- Add a seller dimension, to separate late deliveries caused by slow sellers from those caused by slow carriers.
- Fit a simple model (logistic regression) of positive review against days late, region and category, to size the effect of lateness with the others held constant.
- Move the models to dbt for lineage and documentation, keeping the same SQL.
- Run the same models on a South African dataset if I can find a public one with delivery dates.
