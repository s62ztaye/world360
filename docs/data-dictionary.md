# Data dictionary

Every object below lives in the `world360` schema, created by `sql/001_world360_schema.sql` and `sql/002_world360_views.sql`. The pipeline owns the schema and writes nothing outside it.

## Tables

### world360.country

One row per economy the World Bank publishes. Aggregates (regions, income bands, "World") are kept but flagged, so a chart cannot plot a group next to a country by accident.

| Column | Type | Notes |
| --- | --- | --- |
| `iso3` | text, PK | ISO 3166-1 alpha-3, as the publisher codes it |
| `iso2` | text | ISO alpha-2 |
| `country_name` | text | publisher's English name |
| `region` | text | World Bank region |
| `income_level` | text | low, lower middle, upper middle, high |
| `lending_type` | text | IDA, IBRD, blend, not classified |
| `capital` | text | capital city |
| `latitude`, `longitude` | double precision | for maps |
| `is_aggregate` | boolean | true for groups, false for countries |
| `updated_at` | timestamptz | last refresh |

296 rows: 217 countries, 79 aggregates.

### world360.indicator

The catalogue, and the contract between the pipeline and everything that reads the warehouse.

| Column | Type | Notes |
| --- | --- | --- |
| `code` | text, PK | publisher's code, for example `NY.GDP.MKTP.CD` |
| `name_en`, `name_he` | text | label in both languages |
| `unit` | text | US$, %, years, per 1,000, t CO2e |
| `topic` | text | Economy, Society, Technology, Environment |
| `source` | text | `worldbank` or `who` |
| `value_min`, `value_max` | double precision | the plausible range validation enforces |

### world360.observation

| Column | Type | Notes |
| --- | --- | --- |
| `iso3` | text, FK to country | |
| `indicator_code` | text, FK to indicator | |
| `year` | smallint | completed calendar year only |
| `value` | double precision | never zero-filled: a missing value is a missing row |
| `source` | text | publisher that supplied the value |
| `run_id` | bigint, FK to etl_run | which run wrote it |

Primary key `(iso3, indicator_code, year)`, index on `(indicator_code, year)`. 158,504 rows.

### world360.etl_run

`run_id`, `started_at`, `finished_at`, `status` (`running`, `success`, `failed`), `rows_loaded`, `countries`, `indicators`, `checks_passed`, `checks_warned`, `checks_failed`, `detail` (jsonb).

### world360.data_quality_check

`run_id`, `check_name`, `family`, `status` (`pass`, `warn`, `fail`), `blocking`, `metric`, `detail`, `findings` (jsonb, offending rows capped at 200). Primary key `(run_id, check_name)`.

### world360.source_snapshot

`source`, `dataset`, `indicator_code`, `fetched_at`, `publisher_note` (the publisher's own last-updated stamp), `source_url`, `row_count`. This is how a number on the dashboard is traced back to the call that produced it.

## Views

### world360.v_country_year

One row per country and year: `iso3`, `country_name`, `region`, `income_level`, `year`, then one column per measure:

`gdp_bn`, `gdp_pc`, `gdp_growth`, `inflation`, `unemployment`, `population`, `population_growth`, `life_exp`, `fertility`, `urban_pct`, `pop65_pct`, `under5_mortality`, `health_spend_pct_gdp`, `edu_spend_pct_gdp`, `internet_pct`, `mobile_per100`, `electricity_pct`, `energy_pc`, `forest_pct`, `co2_pc`, `trade_pct_gdp`, `fdi_pct_gdp`, and `measures_present` (how many of the 24 measures that row carries).

Non-aggregate countries only, completed years only (1990 to `current year - 1`), so a forecast can never be read as a measurement.

### world360.v_panel

The same 18 columns, in the same order, as `public.world360_panel`: `country`, `iso3`, `region`, `income_group`, `geo_type`, `year`, `gdp_bn`, `gdp_growth`, `gdp_pc`, `population`, `life_exp`, `unemployment`, `co2_pc`, `inflation`, `weo_growth`, `gov_debt`, `hpi_real`, `hdi`.

`weo_growth`, `gov_debt`, `hpi_real` and `hdi` are `null` here on purpose: they come from IMF WEO, BIS and UNDP, which this pipeline does not collect yet. The columns exist so the view can replace the old one without breaking a report.

### world360.v_latest, v_latest_year, v_year_completeness

`v_year_completeness` counts countries and the average `measures_present` per year. `v_latest_year` is the newest year where the average is at least 15, currently 2024. `v_latest` is `v_country_year` filtered to that year: 217 rows.

### world360.v_region_year

`region`, `year`, `countries`, `gdp_bn`, `population`, `avg_gdp_pc`, `avg_life_exp`, `avg_co2_pc`, `avg_internet_pct`.

### world360.v_coverage

`indicator_code`, `name_en`, `topic`, `year`, `countries_reporting`.

### world360.v_data_quality, world360.v_etl_runs

`v_data_quality` holds the checks of the newest finished run: `run_id`, `finished_at`, `check_name`, `family`, `status`, `blocking`, `metric`, `detail`. `v_etl_runs` holds the run history with `duration_seconds`.
