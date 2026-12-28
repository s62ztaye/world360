# World360

**A country-statistics warehouse that refreshes itself, and the dashboard on top of it.**

[![Refresh World360 warehouse](https://github.com/s62ztaye/world360/actions/workflows/refresh.yml/badge.svg)](https://github.com/s62ztaye/world360/actions/workflows/refresh.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![PostgreSQL 18 on Neon](https://img.shields.io/badge/postgres-18_on_neon-336791)](https://neon.tech/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Twenty-four indicators for 217 countries, from two official publishers, validated on every run and loaded into Postgres on a schedule. Looker Studio and KNIME read the same views, so the dashboard, the desktop analysis and the SQL all tell one story.

**עברית:** [README.he.md](README.he.md)

## Architecture

![World360 architecture and data flow](docs/architecture.png)

Two publishers feed a Python ETL. A scheduled GitHub Action runs that ETL with a single repository secret. The ETL validates, then writes one schema in one transaction. Consumers read views, never tables. Every host, object name and secret location is on the diagram; no secret value is.

## Quickstart

```bash
git clone https://github.com/s62ztaye/world360.git
cd world360
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# fetch from the official APIs and validate, writing nothing
python -m etl.run --dry-run --report run.json

# refresh a database you own
export DATABASE_URL='postgresql://user:pass@host/db?sslmode=require'
python -m etl.run --report run.json

# tests: 8 of them, no network, no database
python -m pytest -q
```

The dry run needs no credentials at all, because both publishers are free and key-less.

## Dashboard

![World360 dashboard](docs/screenshots/dashboard-overview.png)

*Screenshot slot: the Looker Studio report built on `world360.v_country_year`. See [docs/screenshots](docs/screenshots) for the capture list.*

The report filters by country and by OECD membership, sorts any measure high to low, and reads the reference year from `world360.v_latest_year` so it never shows a half-filled year.

## What is in the repository

| Path | What it holds |
| --- | --- |
| `etl/` | the pipeline: source clients, transform, validation, load, CLI |
| `etl/config.py` | the indicator catalogue, the year window, the pinned OECD list and reference values |
| `sql/` | every query in the project, see the table below |
| `tools/` | `build_data_dictionary.py`, which regenerates the dictionary from the live catalog |
| `tests/` | unit tests for transform and validation, no network and no database |
| `knime/` | the KNIME workflow and its Hebrew walkthrough |
| `docs/` | architecture and ERD images, data dictionary, decisions, screenshot slots |
| `.github/workflows/` | the scheduled refresh |

### The queries

| File | What it holds |
| --- | --- |
| `sql/001_world360_schema.sql` | tables, keys and comments. Idempotent, applied on every run |
| `sql/002_world360_views.sql` | the nine serving views, including the derived measures |
| `sql/010_extracts.sql` | every extract the pipeline performs, with the exact endpoint that was called and the stored equivalent |
| `sql/020_consumer_queries.sql` | what Looker Studio and KNIME actually run, query by query |
| `sql/030_analysis_queries.sql` | twelve ready-made analyses: rankings, OECD split, growth leaders, access gaps, emissions, region trends, data health |
| `sql/040_quality_queries.sql` | the SQL behind the validation layer, so anyone can run the checks by hand |

All of them are read-only and were run against the live branch on 2026-12-28.

## Data model

![World360 entity relationship diagram](docs/erd-core.png)

| Object | Grain | Size |
| --- | --- | --- |
| `world360.country` | one row per economy, aggregates flagged | 296 rows |
| `world360.indicator` | one row per measure, with unit and plausible range | 24 rows |
| `world360.observation` | country x indicator x year, no zero-filling | 158,504 rows |
| `world360.oecd_membership` | one row per economy, 38 OECD | 296 rows |
| `world360.etl_run`, `data_quality_check`, `source_snapshot` | run log, check results, provenance | grows weekly |

Nine serving views sit on top. The ones that matter most:

| View | What it gives you |
| --- | --- |
| `world360.v_country_year` | wide panel, one column per measure, plus `is_oecd`, `gdp_pc_growth`, `gdp_5y_change_pct`, `gdp_rank_world`, `gdp_pc_rank_world` |
| `world360.v_latest` | one row per country for the reference year, currently 2024 |
| `world360.v_latest_year` | the reference year itself, derived from data completeness |
| `world360.v_data_quality` | the newest run's 13 checks, ready for a data-health tile |
| `world360.v_panel` | 18-column drop-in replacement for the legacy `public.world360_panel` |

Field by field detail is in [docs/data-dictionary.md](docs/data-dictionary.md): every schema, table, view and column, with type, unit, meaning in English and Hebrew, source and keys. The whole branch, including the older `warehouse` and `atlas` schemas, is in [docs/erd-inventory.png](docs/erd-inventory.png).

## Data sources

| Publisher | Dataset | What we take | Key |
| --- | --- | --- | --- |
| World Bank | World Development Indicators | 22 indicators across economy, society, technology, energy, environment | none |
| WHO | Global Health Observatory | life expectancy and healthy life expectancy, both sexes | none |

Every observation keeps its source, the fetch time and the publisher's own last-updated stamp in `world360.source_snapshot`.

## Validation

Thirteen checks run before anything is written. Blocking failures stop the load and leave the warehouse untouched.

| Check | Family | Blocking | What it catches |
| --- | --- | --- | --- |
| `country_iso3_unique`, `countries_present` | structure | yes | duplicated or missing countries |
| `fact_key_unique`, `fact_country_fk` | structure | yes | duplicate observations, orphan rows |
| `fact_year_window` | structure | yes | a year outside 1990 to last completed year, so a forecast cannot leak in |
| `indicator_not_empty`, `indicator_country_coverage` | coverage | yes / warn | an indicator that quietly stopped returning data |
| `value_ranges` | plausibility | yes | impossible values, for example a percentage above 100 |
| `official_tripwires` | reconciliation | no | our numbers drifting from five pinned World Bank values |
| `worldbank_vs_who` | reconciliation | no | the two publishers disagreeing about the same country-year |
| `oecd_list_matches_published` | reconciliation | no | the pinned OECD list drifting from `warehouse.oecd_membership` |
| `indicator_freshness`, `panel_newest_year` | freshness | no | a publisher that stopped publishing |

Two findings worth knowing about:

- **2025 is not usable yet.** It exists in the source but carries 11 of 24 measures on average, against 18.8 in 2024 and 22 in 2023. The dashboard's reference year therefore comes from the data, not the calendar.
- **The publishers disagree about life expectancy.** 4,439 country-years are comparable; the median difference is 0.23 years, but 1,358 differ by more than 1.5, and Central African Republic, Nigeria and Guyana differ by around 10. That is WHO methodology against the UN population estimates the World Bank uses. It is reported, not hidden.

## Automation

```yaml
on:
  schedule: [{ cron: "10 4 * * 1" }]   # Mondays 04:10 UTC
  workflow_dispatch:                    # manual run, with a dry-run switch
```

The job installs dependencies, runs the unit tests, refreshes the warehouse, writes a run summary to the Actions page and keeps the JSON report as an artifact. It needs one secret:

| Secret | What it holds |
| --- | --- |
| `DATABASE_URL` | connection string for the Neon dev branch |

## Documentation

| Document | Contents |
| --- | --- |
| [docs/data-dictionary.md](docs/data-dictionary.md) | every table and view, column by column |
| [docs/decisions.md](docs/decisions.md) | what was chosen, what was left out, why, and the change log |
| [knime/README.he.md](knime/README.he.md) | the KNIME workflow, in Hebrew, including where the password comes from |
| [CONTRIBUTING.md](CONTRIBUTING.md) | how to run it, how to add an indicator, house rules |

## Known limitations

- `public.world360_panel` is legacy. It mixes actuals with IMF projections to 2031, which is why `gdp_bn` is empty there for 2026-2031. Nothing new reads it: KNIME moved to `world360.v_panel` and `world360.v_latest`, Looker reads `world360.v_country_year`. Repointing the public view is one `create or replace`, left to an explicit decision so a live report does not break mid-build.
- The dev branch has about 78 MiB free on the free plan. `world360` uses 23 MB and the load truncates before inserting, so a refresh does not grow the footprint.
- Twenty-four measures is a deliberate balance: enough for a varied dashboard, light enough to stay fast. `world360.v_coverage` shows exactly which country-year is thin.

## License and attribution

Code under [MIT](LICENSE). The data belongs to its publishers: World Bank terms of use, WHO terms of use. This project redistributes nothing it did not fetch from their public APIs.
