# Olist Cohort Retention and Funnel Analysis: common commands. Run `make help` for the list.

# psql reads PGHOST/PGPORT/PGUSER from your environment if your server is not the local default.
DB ?= olist_cohort_retention_funnel

.PHONY: help setup config download load build check pipeline findings charts lab test lint format clean

help:  ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup:  ## Create the Python 3.12 venv and install pinned dependencies
	uv sync

config:  ## Show the resolved database and data settings
	uv run olist config

download:  ## Download the eight Olist CSVs (about 65 MB) into data/raw, checksum-verified
	uv run olist download

load:  ## Create the database if needed and COPY the CSVs into the raw schema
	uv run olist load

build:  ## Rebuild the staging and analytics schemas from sql/models
	uv run olist build

check:  ## Run the data-quality checks (fails on any error-level rule)
	uv run olist check

pipeline: download load build check  ## Run the whole pipeline end to end

findings:  ## Print the answers to the README questions (pure SQL via psql)
	psql -d $(DB) -X -q -v ON_ERROR_STOP=1 -f sql/analysis/findings.sql

charts:  ## Execute the notebook top to bottom and refresh docs/charts/*.png
	uv run jupyter nbconvert --to notebook --execute --inplace notebooks/cohort_funnel_charts.ipynb

lab:  ## Open JupyterLab to explore the notebook
	uv run jupyter lab notebooks/cohort_funnel_charts.ipynb

test:  ## Run the tests (database tests use a throwaway test database)
	uv run pytest

lint:  ## Check lint rules and formatting
	uv run ruff check .
	uv run ruff format --check .

format:  ## Auto-fix lint issues and format the code
	uv run ruff check --fix .
	uv run ruff format .

clean:  ## Remove caches (keeps downloaded data and the database)
	rm -rf .pytest_cache .ruff_cache
