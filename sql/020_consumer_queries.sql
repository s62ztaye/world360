-- =====================================================================
-- 020_consumer_queries.sql
-- Exactly what each consumer runs, so the dashboard, the desktop
-- workflow and the SQL can be reviewed together. Read-only.
-- =====================================================================

-- C1. Looker Studio, custom query for the main report page
-- Connector: PostgreSQL (Neon dev branch), custom SQL. One row per
-- country-year, so the report can filter by country and by is_oecd and
-- sort any measure high to low.
select iso3, country_name, region, income_level, is_oecd, year,
       gdp_bn, gdp_pc, gdp_growth, gdp_pc_growth, gdp_5y_change_pct,
       inflation, unemployment, population, life_exp, fertility,
       urban_pct, pop65_pct, under5_mortality, health_spend_pct_gdp,
       edu_spend_pct_gdp, internet_pct, mobile_per100, electricity_pct,
       energy_pc, forest_pct, co2_pc, trade_pct_gdp, fdi_pct_gdp,
       gdp_rank_world, gdp_pc_rank_world, measures_present
from world360.v_country_year
order by year desc, gdp_rank_world;

-- C2. Looker Studio, the reference-year snapshot page.
-- The year is not hard-coded: v_latest_year derives it from data
-- completeness, so the page never shows a half-filled year.
select l.*
from world360.v_latest l
order by l.gdp_rank_world;

-- C3. Looker Studio, the year filter
select year from world360.v_latest_year;

-- C4. KNIME, node "DB Table Selector (#2)", all actual years
select * from world360.v_panel;

-- C5. KNIME, node "DB Table Selector (#7)", reference year
select * from world360.v_latest;

-- C6. Legacy view, still on the branch for an existing report.
-- KNIME no longer reads it; Looker reads v_country_year instead.
select * from public.world360_panel;
