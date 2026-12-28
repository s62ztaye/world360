# Decisions and change log

Written so that the next person can see what was chosen, what was left out, and why. Every item here is reversible.

## 1. The pipeline owns a new schema instead of writing into the existing warehouse

The dev branch already contained three schemas built by earlier work: `warehouse` (a multi-source release warehouse, 63.8M values in `warehouse.fact`), `atlas` (a parallel fact model, 2.5M observations) and `world_bank` (a small earlier World Bank build). Writing into any of them would have meant guessing at another pipeline's invariants.

Instead the ETL creates and owns `world360`, with a foreign-key-clean star schema, and exposes serving views. Nothing outside `world360` is created, altered or dropped. The dashboard can move over one view at a time.

## 2. `public.world360_panel` is left alone, and a drop-in replacement is provided

The existing view mixes actual values with IMF WEO projections to 2031. That is the mechanical cause of the complaint that the data is "missing and contradictory": rows exist for 2026-2031 only because a forecast series is populated, while `gdp_bn` is empty for those years, and nothing in the row says which numbers are measured and which are projected.

`world360.v_panel` carries the same 18 column names in the same order, sourced only from validated actual-year data. Repointing `public.world360_panel` at it is one `create or replace view`. It is deliberately not done yet, because a Looker dashboard is being built against the current definition and a silent swap mid-build would be worse than the status quo.

## 3. Only completed calendar years are ingested

`YEAR_MAX = current year - 1`. The current year is excluded because the publisher fills it unevenly for months. On the current data, 2025 exists in the source but carries only 11 of 24 measures on average, against 18.8 in 2024. The dashboard's reference year is therefore derived from the data (`world360.v_latest_year`, currently 2024), not from the calendar.

## 4. Two publishers, 24 measures

Depth and variety are in tension on a free 1 GiB branch. The choice:

- **Included:** 22 World Bank WDI indicators across economy, society, technology, energy and environment, plus 2 WHO GHO measures, so that every dashboard claim can be cross-checked against a second publisher.
- **Left out for now:** the IMF WEO projections, BIS residential property prices and UNDP HDI that the old panel exposed, because each needs its own loader and its own licence review. `world360.v_panel` keeps the columns as `null` rather than dropping them.
- **Already in the branch and not duplicated:** `warehouse.fact` holds WDI_FULL with 1,497 series, UN WPP, UN AMA, OECD, ILO and BIS data. The pipeline re-fetches the 22 indicators it needs from the official API rather than reading another pipeline's tables, so a refresh works from a clean clone with no dependency on history. The cost is about 23 MB.

If the balance needs to shift, `etl/config.py` is the only file to edit: adding an indicator is one line, and validation picks up its range, coverage and freshness automatically.

## 5. Validation blocks the write, reconciliation only warns

A blocking failure (bad keys, impossible values, an empty indicator, a year outside the window) stops the run before anything is written. Reconciliation findings (a publisher revising a value, or two publishers disagreeing) are recorded as warnings, because stopping a weekly refresh on a legitimate revision would train people to ignore red builds.

## 6. Reconciliation is part of the pipeline, not a one-off audit

`official_tripwires` pins five values read from the World Bank API on 2026-12-28 (USA and Israel population, USA, China and Israel GDP, all 2024). `worldbank_vs_who` compares 4,439 country-years of life expectancy across the two publishers. Current result: median difference 0.23 years, 1,358 country-years above 1.5 years, largest gaps in Central African Republic, Nigeria and Guyana, all explained by WHO versus UN population-estimate methodology.

## 7. Storage budget

The dev branch holds about 946 MiB of a 1 GiB cap. `world360` uses 23 MB: 158,504 observations plus four small dimensions and their indexes. A weekly refresh rewrites the observation table inside one transaction, so the footprint stays flat rather than growing per run.

## Change log

| Date | Change |
| --- | --- |
| 2026-12-28 | Added `docs/architecture.png` (sources, ETL, schedule, Neon, consumers, with hosts and secret locations by name) and rebuilt `docs/erd-core.png` as an ERD with join keys. |
| 2026-12-28 | Added `is_oecd` (pinned 38-country list, cross-checked against `warehouse.oecd_membership`) plus `gdp_pc_growth`, `gdp_5y_change_pct`, `gdp_rank_world`, `gdp_pc_rank_world`, all appended to `v_country_year` and `v_latest` so existing columns keep their positions. |
| 2026-12-28 | Pipeline, schema, eight views, 12 validation checks, weekly workflow, ERD, English and Hebrew documentation. `knime/` folder created and the workflow moved into it. |
