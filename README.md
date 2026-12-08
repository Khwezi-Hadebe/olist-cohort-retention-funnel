# Olist Cohort Retention and Funnel Analysis

Monthly retention cohorts and an order funnel for the Olist Brazilian e-commerce dataset, written in plain PostgreSQL SQL (CTEs and window functions), with a short Jupyter notebook for the charts.

> Work in progress. This README grows with each milestone.

## The problem

Online retailers spend heavily to win a first order, but profit usually comes from the second and third. I want to answer two questions with SQL alone:

1. Of the customers who first bought in a given month, how many came back in later months?
2. Where do orders fall out between checkout and a happy, returning customer?

## Plan

- [x] Project skeleton, tooling and configuration
- [x] Download the Olist CSVs and load them into PostgreSQL, with staging models and data-quality checks
- [x] Cohort retention and funnel models in SQL, tested against a hand-built fixture dataset
- [x] Notebook with charts (`notebooks/cohort_funnel_charts.ipynb`), saved to `docs/charts/`
- [ ] Findings, final README and next steps

## Data

The [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0): about 99,000 orders placed between September 2016 and October 2018. Kaggle needs a login to download, so `make download` fetches the same eight CSVs from a public GitHub mirror and checks each one against a pinned SHA-256, so a changed file is caught before it reaches the database.

## Running it so far

Requirements: [uv](https://docs.astral.sh/uv/) and a local PostgreSQL server (I use Postgres.app, version 17).

```bash
make setup      # creates .venv with Python 3.12 and the pinned dependencies
cp .env.example .env   # optional: only needed if your Postgres is not on localhost:5432 as your OS user
make pipeline   # download -> load -> build -> check
make findings   # prints the answers, straight from SQL
make charts     # runs the notebook and refreshes docs/charts/*.png
make test
```

The pipeline creates one database, `olist_cohort_retention_funnel`, with three schemas:

| Schema      | Built by                                   | What is in it                                                          |
|-------------|--------------------------------------------|------------------------------------------------------------------------|
| `raw`       | `sql/raw/00_create_raw_tables.sql`         | The eight CSVs as loaded, columns named as in the source               |
| `staging`   | `sql/models/10_staging.sql`                | One clean row per order in `staging.orders`, plus the quality checks   |
| `analytics` | `sql/models/20_...` to `40_funnel.sql`     | Cohort retention matrix and summary, repeat purchases, order funnel and funnel by segment |

The tests create and drop a second database, `olist_cohort_retention_funnel_test`.

## Charts

![Order funnel](docs/charts/order_funnel.png)
![Retention heatmap](docs/charts/retention_heatmap.png)
