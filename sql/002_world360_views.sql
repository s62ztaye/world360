-- Serving views. These are what Looker Studio, KNIME and the README describe.
create or replace view world360.v_country_base as
select c.iso3,
       c.country_name,
       c.region,
       c.income_level,
       o.year,
       max(o.value) filter (where o.indicator_code = 'NY.GDP.MKTP.CD') / 1e9 as gdp_bn,
       max(o.value) filter (where o.indicator_code = 'NY.GDP.PCAP.CD')       as gdp_pc,
       max(o.value) filter (where o.indicator_code = 'NY.GDP.MKTP.KD.ZG')    as gdp_growth,
       max(o.value) filter (where o.indicator_code = 'FP.CPI.TOTL.ZG')       as inflation,
       max(o.value) filter (where o.indicator_code = 'SL.UEM.TOTL.ZS')       as unemployment,
       max(o.value) filter (where o.indicator_code = 'SP.POP.TOTL')          as population,
       max(o.value) filter (where o.indicator_code = 'SP.POP.GROW')          as population_growth,
       max(o.value) filter (where o.indicator_code = 'SP.DYN.LE00.IN')       as life_exp,
       max(o.value) filter (where o.indicator_code = 'SP.DYN.TFRT.IN')       as fertility,
       max(o.value) filter (where o.indicator_code = 'SP.URB.TOTL.IN.ZS')    as urban_pct,
       max(o.value) filter (where o.indicator_code = 'SP.POP.65UP.TO.ZS')    as pop65_pct,
       max(o.value) filter (where o.indicator_code = 'SH.DYN.MORT')          as under5_mortality,
       max(o.value) filter (where o.indicator_code = 'SH.XPD.CHEX.GD.ZS')    as health_spend_pct_gdp,
       max(o.value) filter (where o.indicator_code = 'SE.XPD.TOTL.GD.ZS')    as edu_spend_pct_gdp,
       max(o.value) filter (where o.indicator_code = 'IT.NET.USER.ZS')       as internet_pct,
       max(o.value) filter (where o.indicator_code = 'IT.CEL.SETS.P2')       as mobile_per100,
       max(o.value) filter (where o.indicator_code = 'EG.ELC.ACCS.ZS')       as electricity_pct,
       max(o.value) filter (where o.indicator_code = 'EG.USE.PCAP.KG.OE')    as energy_pc,
       max(o.value) filter (where o.indicator_code = 'AG.LND.FRST.ZS')       as forest_pct,
       max(o.value) filter (where o.indicator_code = 'EN.GHG.CO2.PC.CE.AR5') as co2_pc,
       max(o.value) filter (where o.indicator_code = 'NE.TRD.GNFS.ZS')       as trade_pct_gdp,
       max(o.value) filter (where o.indicator_code = 'BX.KLT.DINV.WD.GD.ZS') as fdi_pct_gdp,
       count(o.value)                                                        as measures_present
from world360.country c
join world360.observation o on o.iso3 = c.iso3
where not c.is_aggregate
group by c.iso3, c.country_name, c.region, c.income_level, o.year;

comment on view world360.v_country_base is 'Wide country-year panel, actual years only, one column per measure (no derived columns).';

-- v_country_year adds the membership flag and the derived measures. New
-- columns are appended at the end so existing consumers keep their column
-- order and names.
create or replace view world360.v_country_year as
with base as (
    select * from world360.v_country_base
)
select b.*,
       coalesce(m.is_oecd, 'Non-OECD')                                            as is_oecd,
       round((((b.gdp_pc / nullif(prev.gdp_pc, 0)) - 1) * 100)::numeric, 2)::double precision as gdp_pc_growth,
       round((((b.gdp_bn / nullif(prev5.gdp_bn, 0)) - 1) * 100)::numeric, 2)::double precision as gdp_5y_change_pct,
       rank() over (partition by b.year order by b.gdp_bn desc nulls last)        as gdp_rank_world,
       rank() over (partition by b.year order by b.gdp_pc desc nulls last)        as gdp_pc_rank_world
from base b
left join world360.oecd_membership m on m.iso3 = b.iso3
left join base prev  on prev.iso3 = b.iso3 and prev.year = b.year - 1
left join base prev5 on prev5.iso3 = b.iso3 and prev5.year = b.year - 5;

comment on view world360.v_country_year is 'Wide country-year panel plus is_oecd, year-over-year GDP per capita growth, five-year GDP change and world ranks.';


-- Drop-in replacement for public.world360_panel: identical column names and
-- order, so Looker and KNIME keep working if the panel is repointed here.
create or replace view world360.v_panel as
select country_name as country,
       iso3,
       coalesce(region, 'Unknown')          as region,
       coalesce(income_level, 'Unknown')    as income_group,
       'Country'::text                      as geo_type,
       year,
       gdp_bn,
       gdp_growth,
       gdp_pc,
       population,
       life_exp,
       unemployment,
       co2_pc,
       inflation,
       null::double precision               as weo_growth,
       null::double precision               as gov_debt,
       null::double precision               as hpi_real,
       null::double precision               as hdi
from world360.v_country_year;

comment on view world360.v_panel is 'Same 18 columns as public.world360_panel, sourced from validated World Bank data, actual years only.';

-- A calendar year is not the same as a complete year: the publisher keeps
-- filling last year's cells for months. The reference year is the newest year
-- in which an average country reports at least 15 of the 24 measures.
create or replace view world360.v_year_completeness as
select year,
       count(*)                        as countries,
       round(avg(measures_present), 1) as avg_measures,
       min(measures_present)           as min_measures,
       max(measures_present)           as max_measures
from world360.v_country_year
group by year;

comment on view world360.v_year_completeness is 'Per year: how many countries and how many measures on average - shows which years are complete.';

create or replace view world360.v_latest_year as
select max(year) as year
from world360.v_year_completeness
where avg_measures >= 15;

comment on view world360.v_latest_year is 'The reference year for the dashboard: newest year with a reasonably complete panel.';

create or replace view world360.v_latest as
select cy.*
from world360.v_country_year cy
join world360.v_latest_year ly on ly.year = cy.year;

comment on view world360.v_latest is 'One row per country for the reference year - the default snapshot for maps and rankings.';

create or replace view world360.v_region_year as
select region,
       year,
       count(*)                as countries,
       sum(gdp_bn)             as gdp_bn,
       sum(population)         as population,
       avg(gdp_pc)             as avg_gdp_pc,
       avg(life_exp)           as avg_life_exp,
       avg(co2_pc)             as avg_co2_pc,
       avg(internet_pct)       as avg_internet_pct
from world360.v_country_year
where region is not null
group by region, year;

comment on view world360.v_region_year is 'Region-year aggregates for trend charts and small multiples.';

create or replace view world360.v_coverage as
select o.indicator_code,
       i.name_en,
       i.topic,
       o.year,
       count(distinct o.iso3) as countries_reporting
from world360.observation o
join world360.indicator i on i.code = o.indicator_code
group by o.indicator_code, i.name_en, i.topic, o.year;

comment on view world360.v_coverage is 'How many countries report each indicator in each year - the depth/variety view.';

create or replace view world360.v_data_quality as
select r.run_id,
       r.finished_at,
       c.check_name,
       c.family,
       c.status,
       c.blocking,
       c.metric,
       c.detail
from world360.data_quality_check c
join world360.etl_run r on r.run_id = c.run_id
where r.run_id = (select max(run_id) from world360.etl_run where status in ('success', 'failed'));

comment on view world360.v_data_quality is 'Validation results of the newest run, for a data-health panel in the dashboard.';

create or replace view world360.v_etl_runs as
select run_id, started_at, finished_at,
       extract(epoch from (finished_at - started_at))::int as duration_seconds,
       status, rows_loaded, countries, indicators,
       checks_passed, checks_warned, checks_failed
from world360.etl_run
order by run_id desc;

comment on view world360.v_etl_runs is 'Run history: when the pipeline last refreshed the warehouse and whether it was clean.';
