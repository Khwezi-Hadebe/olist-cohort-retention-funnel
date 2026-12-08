# Olist Cohort Retention and Funnel Analysis

Monthly retention cohorts and an order funnel for the Olist Brazilian e-commerce dataset, written in plain PostgreSQL SQL (CTEs and window functions), with a short Jupyter notebook for the charts.

> Work in progress. This README grows with each milestone.

## The problem

Online retailers spend heavily to win a first order, but profit usually comes from the second and third. I want to answer two questions with SQL alone:

1. Of the customers who first bought in a given month, how many came back in later months?
2. Where do orders fall out between checkout and a happy, returning customer?

## Plan

- [x] Project skeleton, tooling and configuration
- [ ] Download the Olist CSVs and load them into PostgreSQL
- [ ] Cohort retention and funnel models in SQL
- [ ] Notebook with charts, plus tests on a small fixture dataset
- [ ] Findings, final README and next steps

## Running it so far

Requirements: [uv](https://docs.astral.sh/uv/) and a local PostgreSQL server.

```bash
make setup    # creates .venv with Python 3.12 and the pinned dependencies
make config   # prints the database and paths the project will use
make test
```
