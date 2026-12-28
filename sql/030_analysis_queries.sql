-- =====================================================================
-- 030_analysis_queries.sql
-- Ready-made analysis on top of the warehouse. Every statement is
-- read-only and returns in well under a second on 158k rows.
-- The reference year comes from v_latest_year, never from the calendar.
-- =====================================================================

-- A1. The reference year and how complete it is
select ly.year as reference_year,
       (select count(*) from world360.v_latest) as countries,
       (select avg(measures_present) from world360.v_latest) as avg_measures
from world360.v_latest_year ly;

-- A2. Biggest economies in the reference year
select gdp_rank_world, country_name, region, is_oecd,
       round(gdp_bn::numeric, 1) as gdp_bn, round(gdp_pc::numeric, 0) as gdp_pc,
       round(population::numeric, 0) as population
from world360.v_latest
order by gdp_rank_world
limit 20;

-- A3. OECD versus non-OECD, side by side
select is_oecd,
       count(*)                                  as countries,
       round(sum(gdp_bn)::numeric, 0)            as gdp_bn_total,
       round(avg(gdp_pc)::numeric, 0)            as avg_gdp_pc,
       round(avg(life_exp)::numeric, 1)          as avg_life_exp,
       round(avg(internet_pct)::numeric, 1)      as avg_internet_pct,
       round(avg(co2_pc)::numeric, 2)            as avg_co2_pc
from world360.v_latest
group by is_oecd
order by is_oecd;

-- A4. Fastest and slowest growth in the reference year, countries with
-- a population above one million so city-states do not dominate
select country_name, is_oecd, round(gdp_pc_growth::numeric, 2) as gdp_pc_growth_pct
from world360.v_latest
where population > 1000000 and gdp_pc_growth is not null
order by gdp_pc_growth desc
limit 10;

-- A5. Five-year change, biggest gainers
select country_name, is_oecd, round(gdp_5y_change_pct::numeric, 1) as gdp_change_5y_pct
from world360.v_latest
where gdp_5y_change_pct is not null and gdp_bn is not null
order by gdp_5y_change_pct desc
limit 10;

-- A6. Life expectancy against income, the scatter behind the dashboard
select country_name, is_oecd,
       round(gdp_pc::numeric, 0)   as gdp_pc,
       round(life_exp::numeric, 1) as life_exp
from world360.v_latest
where gdp_pc is not null and life_exp is not null
order by gdp_pc desc;

-- A7. Where electricity, internet and clean fuel access still lag
select country_name, region,
       round(electricity_pct::numeric, 1) as electricity_pct,
       round(internet_pct::numeric, 1)    as internet_pct
from world360.v_latest
where electricity_pct is not null
order by electricity_pct asc
limit 15;

-- A8. Emissions per head, the twenty highest
select country_name, is_oecd, round(co2_pc::numeric, 2) as co2_pc
from world360.v_latest
where co2_pc is not null
order by co2_pc desc
limit 20;

-- A9. Region trends: GDP and population by region and year
select region, year, countries,
       round(gdp_bn::numeric, 0)  as gdp_bn,
       round(population::numeric, 0) as population
from world360.v_region_year
where year >= 2000
order by region, year;

-- A10. How much data each indicator really has, year by year
select indicator_code, year, countries_reporting
from world360.v_coverage
where year >= 2015
order by indicator_code, year desc;

-- A11. Health of the newest run, for a data-quality tile
select check_name, family, status, detail
from world360.v_data_quality
order by case status when 'fail' then 1 when 'warn' then 2 else 3 end, check_name;

-- A12. Run history, with durations
select run_id, started_at, finished_at, duration_seconds, status,
       rows_loaded, checks_passed, checks_warned, checks_failed
from world360.v_etl_runs
order by run_id desc
limit 10;
