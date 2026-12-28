# World360

[![Refresh World360 warehouse](https://github.com/s62ztaye/world360-knime/actions/workflows/refresh.yml/badge.svg)](https://github.com/s62ztaye/world360-knime/actions/workflows/refresh.yml)

A country-statistics warehouse that refreshes itself. A Python pipeline pulls 24 indicators from two official publishers, validates every value, and loads the result into a Postgres warehouse on Neon. Looker Studio and a KNIME workflow read the same tables, so the dashboard, the notebook and the SQL all tell one story.

**Hebrew version:** [README.he.md](README.he.md)

![Architecture and data flow](docs/architecture.png)

The same picture in words: two official publishers feed a Python ETL, a scheduled GitHub Action runs that ETL with one repository secret, the ETL writes one schema on a Neon branch, and Looker Studio and KNIME read views from that schema. Every host, object name and secret location is on the diagram; no secret value is.

![Entity relationship diagram](docs/erd-core.png)

## What it does

| Step | What happens | Where |
| --- | --- | --- |
| 1. Fetch | 22 World Bank indicators and 2 WHO indicators, 1990 to the last completed calendar year | `etl/sources/` |
| 2. Validate | 12 checks: structure, coverage, plausibility, freshness, reconciliation against the publisher | `etl/validate.py` |
| 3. Load | One transaction into the `world360` schema; a failed run writes nothing | `etl/load.py` |
| 4. Serve | Eight views for the dashboard, the KNIME workflow and ad-hoc SQL | `sql/002_world360_views.sql` |
| 5. Refresh | GitHub Actions, every Monday 04:10 UTC, plus a manual trigger | `.github/workflows/refresh.yml` |

## Data sources

Both are official, free and key-less, so the pipeline runs from a fresh clone with no accounts.

| Publisher | Dataset | What we take | API |
| --- | --- | --- | --- |
| World Bank | World Development Indicators | 22 indicators across economy, society, technology, energy and environment | `api.worldbank.org/v2` |
| WHO | Global Health Observatory | Life expectancy and healthy life expectancy, both sexes | `ghoapi.azureedge.net/api` |

Every observation keeps its source, the fetch time and the publisher's own last-updated stamp in `world360.source_snapshot`, so any number on the dashboard can be traced back to the call that produced it.

## Data model

Everything the pipeline owns lives in one schema, `world360`. It never writes outside it.

| Object | Type | Grain | Rows |
| --- | --- | --- | --- |
| `world360.country` | table | one row per economy, 217 real countries plus 79 aggregates | 296 |
| `world360.indicator` | table | one row per measure, with unit and plausible range | 24 |
| `world360.observation` | table | country x indicator x year | 158,504 |
| `world360.etl_run` | table | one row per pipeline run | grows weekly |
| `world360.data_quality_check` | table | one row per check per run | 12 per run |
| `world360.source_snapshot` | table | provenance per indicator per run | 24 per run |
| `world360.oecd_membership` | table | one row per country: `is_oecd` = OECD or Non-OECD | 296 |

Serving views:

| View | What it gives you |
| --- | --- |
| `world360.v_country_year` | wide panel, one column per measure, actual years only, plus `is_oecd`, `gdp_pc_growth`, `gdp_5y_change_pct`, `gdp_rank_world`, `gdp_pc_rank_world` |
| `world360.v_latest` | one row per country for the reference year (currently 2024) |
| `world360.v_latest_year` | the reference year itself, for dashboard filters |
| `world360.v_year_completeness` | how complete each year is, country and measure counts |
| `world360.v_region_year` | region-year aggregates for trend charts |
| `world360.v_coverage` | countries reporting each indicator each year |
| `world360.v_data_quality` | the checks of the newest run, ready for a data-health tile |
| `world360.v_etl_runs` | run history with durations and pass/warn/fail counts |
| `world360.v_panel` | drop-in replacement for `public.world360_panel`: same 18 columns, clean data |
| `world360.v_country_base` | the wide panel without the derived columns, for anything that needs the raw measures |

The full catalog, including the older `warehouse`, `atlas` and `world_bank` schemas that were already in the database, is in [docs/erd-inventory.png](docs/erd-inventory.png). The field-by-field reference is in [docs/data-dictionary.md](docs/data-dictionary.md).

## Validation

The pipeline refuses to write when a blocking check fails. Warnings are recorded and shown on the dashboard.

| Check | Family | Blocking | What it catches |
| --- | --- | --- | --- |
| `country_iso3_unique`, `countries_present` | structure | yes | duplicated or missing countries |
| `fact_key_unique`, `fact_country_fk` | structure | yes | duplicate observations, orphan rows |
| `fact_year_window` | structure | yes | any year outside 1990 to last completed year, so no forecast year can leak in |
| `indicator_not_empty`, `indicator_country_coverage` | coverage | yes / warn | an indicator that silently stopped returning data |
| `value_ranges` | plausibility | yes | impossible values, for example a percentage above 100 |
| `official_tripwires` | reconciliation | no | our numbers drifting from five pinned World Bank values |
| `worldbank_vs_who` | reconciliation | no | the two publishers disagreeing about the same country-year |
| `oecd_list_matches_published` | reconciliation | no | the pinned 38-country OECD list drifting from `warehouse.oecd_membership` |
| `indicator_freshness`, `panel_newest_year` | freshness | no | a publisher that stopped publishing |

### What reconciliation actually found

Running the check on the current data: 4,439 country-years of life expectancy are comparable between the World Bank and the WHO. The median difference is 0.23 years, the mean 0.57. 1,358 country-years differ by more than 1.5 years, and the largest gaps are where the two publishers genuinely disagree about the same country: Central African Republic around 10 years, Nigeria around 10, Guyana around 10 in the other direction. That is a methodology difference between WHO estimates and the UN population estimates the World Bank uses, not a bug in the pipeline. It is reported instead of hidden, which is the point of the check.

The second finding is about completeness, not correctness. 2025 exists in the source but only 11 of 24 measures are populated on average, against 18.8 in 2024 and 22 in 2023. So the dashboard's reference year is derived from the data (`v_latest_year`, currently 2024), not from the calendar.

## Schedule and secrets

```yaml
on:
  schedule: [{ cron: "10 4 * * 1" }]   # Mondays 04:10 UTC
  workflow_dispatch:                    # manual run, with an optional dry-run switch
```

The workflow needs exactly one secret:

| Secret | What it holds |
| --- | --- |
| `DATABASE_URL` | Postgres connection string for the Neon **dev** branch |

Nothing else is stored: the workflow logs in with that one secret, loads, and exits. A scheduled run that fails validation exits non-zero and leaves the warehouse untouched.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest

# fetch and validate, write nothing
python -m etl.run --dry-run --report run.json

# refresh a database you own
export DATABASE_URL='postgresql://user:pass@host/db?sslmode=require'
python -m etl.run --report run.json

# tests
python -m pytest -q
```

Useful flags: `--cache-dir` reuses previously fetched payloads (handy offline), `--save-cache` writes them, `--force` loads even with a blocking failure (never used by the scheduled run).

## Repository layout

```
.
├── etl/
│   ├── config.py            indicator catalogue, year window, pinned reference values
│   ├── sources/worldbank.py World Bank Indicators API
│   ├── sources/who.py       WHO Global Health Observatory API
│   ├── transform.py         payloads to dimension and fact rows
│   ├── validate.py          the 12 checks
│   ├── load.py              one-transaction load into Neon
│   └── run.py               CLI entry point
├── sql/
│   ├── 001_world360_schema.sql
│   └── 002_world360_views.sql
├── tests/test_pipeline.py   8 unit tests, no network, no database
├── knime/                   KNIME workflow and its Hebrew guide
├── docs/                    ERD images, data dictionary, decisions
└── .github/workflows/refresh.yml
```

## The KNIME workflow

`knime/world360-knime.knwf` reads `world360.v_panel` (all actual years) and `world360.v_latest` (the reference year) read-only, and draws three charts and two tables. Import it with `File > Import KNIME Workflow`. The Hebrew walkthrough, including where to get the password, is in [knime/README.he.md](knime/README.he.md).

## Known limitations

- `public.world360_panel` is legacy: it still mixes actuals with IMF WEO projections to 2031, which is why `gdp_bn` is empty there for 2026-2031 while `weo_growth` is populated. Nothing new reads it - KNIME moved to `world360.v_panel` and `world360.v_latest`, and the Looker dashboard reads `world360.v_country_year`. Repointing the public view at `world360.v_panel` is a one-line change, left to an explicit decision so an existing report does not break mid-build.
- The dev branch has about 78 MiB of storage headroom on the free plan. The `world360` schema uses 23 MB, so a refresh fits, but anything much larger needs the plan reviewed first.
- Coverage is uneven by design: 24 measures is deep enough for a dashboard and light enough to stay fast. `world360.v_coverage` shows exactly which country-year is thin before anyone charts it.

## License

MIT. The data belongs to its publishers: World Bank terms, WHO terms.
