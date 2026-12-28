-- =====================================================================
-- 010_extracts.sql
-- Every extract the pipeline performs, written down as SQL.
--
-- The ETL does not query these sources with SQL: it calls their public
-- HTTP APIs (etl/sources/worldbank.py and etl/sources/who.py) and then
-- writes the result to world360.observation. This file records, for
-- each indicator, the exact endpoint that was called, and gives the
-- query that reproduces the same extract from what we stored. Every
-- statement here is read-only.
--
-- Window: 1990 to the last completed calendar year (YEAR_MIN..YEAR_MAX
-- in etl/config.py). Aggregates are excluded at ingest, never here.
-- =====================================================================

-- E1. Reference data: every economy the World Bank publishes
-- Endpoint: https://api.worldbank.org/v2/country?format=json&per_page=400
-- Loaded into: world360.country
select iso3, iso2, country_name, region, income_level, lending_type,
       capital, latitude, longitude, is_aggregate
from world360.country
order by is_aggregate, country_name;

-- E2. One indicator series
-- Endpoint: https://api.worldbank.org/v2/country/all/indicator/CODE
--           ?format=json&per_page=20000&date=1990:2025
-- The loop over the 22 World Bank codes lives in etl/config.py.
-- This is the stored equivalent, for any single code.
select o.iso3, o.year, o.value, o.source, o.run_id
from world360.observation o
where o.indicator_code = 'NY.GDP.MKTP.CD'
order by o.iso3, o.year;

-- E3. The catalogue actually loaded, with the publisher behind each code
select i.code, i.name_en, i.name_he, i.unit, i.topic, i.source,
       count(o.value)         as observations,
       min(o.year)            as first_year,
       max(o.year)            as last_year,
       count(distinct o.iso3) as countries
from world360.indicator i
left join world360.observation o on o.indicator_code = i.code
group by i.code, i.name_en, i.name_he, i.unit, i.topic, i.source
order by i.topic, i.code;

-- E4. WHO Global Health Observatory
-- Endpoint: https://ghoapi.azureedge.net/api/INDICATOR
--           ?$filter=SpatialDimType eq 'COUNTRY' and Dim1 eq 'SEX_BTSX'
--           and TimeDim ge 1990 and TimeDim le 2025
-- Dim1 is pinned to both sexes, the definition that matches the World
-- Bank series we reconcile against.
select o.iso3, o.year, o.value
from world360.observation o
where o.indicator_code in ('WHOSIS_000001', 'WHOSIS_000002')
order by o.indicator_code, o.iso3, o.year;

-- E5. Provenance: which publisher call produced each indicator, and when
select source, dataset, indicator_code, fetched_at, publisher_note,
       source_url, row_count
from world360.source_snapshot
order by fetched_at desc, indicator_code;
