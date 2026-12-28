-- =====================================================================
-- 040_quality_queries.sql
-- The SQL behind the validation layer, written out so a person can run
-- the same checks by hand. The pipeline runs these as Python checks
-- (etl/validate.py) and stores the result in world360.data_quality_check;
-- these versions read the stored data and should agree with it.
-- Read-only.
-- =====================================================================

-- Q1. Keys and referential integrity: all three must return zero rows
select iso3, count(*) from world360.country group by iso3 having count(*) > 1;

select iso3, indicator_code, year, count(*)
from world360.observation
group by iso3, indicator_code, year having count(*) > 1;

select o.iso3
from world360.observation o
left join world360.country c on c.iso3 = o.iso3
where c.iso3 is null;

-- Q2. No forecast year can be present
select min(year) as first_year, max(year) as last_year,
       count(*) filter (where year >= extract(year from current_date)) as future_rows
from world360.observation;

-- Q3. Coverage floor: every indicator should reach at least 120 countries
select indicator_code, count(distinct iso3) as countries
from world360.observation
group by indicator_code
having count(distinct iso3) < 120
order by countries;

-- Q4. Plausibility: values outside the range the definition allows
select o.indicator_code, o.iso3, o.year, o.value, i.value_min, i.value_max
from world360.observation o
join world360.indicator i on i.code = o.indicator_code
where (i.value_min is not null and o.value < i.value_min)
   or (i.value_max is not null and o.value > i.value_max)
order by o.indicator_code, o.iso3, o.year;

-- Q5. Tripwires: five values pinned from the World Bank API on 2026-12-28
with pinned(iso3, code, year, expected) as (
    values ('USA', 'SP.POP.TOTL', 2024, 340003797.0),
           ('ISR', 'SP.POP.TOTL', 2024, 10002200.0),
           ('USA', 'NY.GDP.MKTP.CD', 2024, 29298013000000.0),
           ('CHN', 'NY.GDP.MKTP.CD', 2024, 18729668435848.0),
           ('ISR', 'NY.GDP.MKTP.CD', 2024, 542284494490.778)
)
select p.iso3, p.code, p.year, p.expected, o.value as stored,
       round((abs(o.value - p.expected) / p.expected * 100)::numeric, 4) as drift_pct
from pinned p
left join world360.observation o
       on o.iso3 = p.iso3 and o.indicator_code = p.code and o.year = p.year
order by drift_pct desc nulls first;

-- Q6. Two publishers, same country-year: World Bank against WHO
select wb.iso3, wb.year,
       round(wb.value::numeric, 1) as worldbank,
       round(who.value::numeric, 1) as who,
       round((who.value - wb.value)::numeric, 1) as difference
from world360.observation wb
join world360.observation who
  on who.iso3 = wb.iso3 and who.year = wb.year
 and who.indicator_code = 'WHOSIS_000001'
where wb.indicator_code = 'SP.DYN.LE00.IN'
  and abs(who.value - wb.value) > 1.5
order by abs(who.value - wb.value) desc
limit 50;

-- Q7. Freshness: newest year per indicator, against the expected year
select indicator_code, max(year) as newest_year,
       extract(year from current_date) - 1 - max(year) as years_behind
from world360.observation
group by indicator_code
order by years_behind desc;

-- Q8. Completeness per year: which years are safe to chart
select * from world360.v_year_completeness order by year desc limit 10;

-- Q9. OECD membership: the pinned list against the other pipeline's table
select (select count(*) from world360.oecd_membership where is_oecd = 'OECD') as pinned_members,
       (select count(*) from warehouse.oecd_membership where is_member)          as warehouse_members,
       (select count(*) from (
            select iso3 from world360.oecd_membership where is_oecd = 'OECD'
            except
            select country_code from warehouse.oecd_membership where is_member) x) as only_in_pinned,
       (select count(*) from (
            select country_code from warehouse.oecd_membership where is_member
            except
            select iso3 from world360.oecd_membership where is_oecd = 'OECD') y) as only_in_warehouse;
