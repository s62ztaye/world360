-- World360 warehouse: objects owned by the Python ETL.
-- Everything is idempotent so the scheduled run can apply it every week.
create schema if not exists world360;

create table if not exists world360.country (
    iso3           text primary key,
    iso2           text,
    country_name   text not null,
    region         text,
    income_level   text,
    lending_type   text,
    capital        text,
    latitude       double precision,
    longitude      double precision,
    is_aggregate   boolean not null default false,
    updated_at     timestamptz not null default now()
);
comment on table world360.country is 'One row per economy the World Bank publishes; is_aggregate=true marks regional and income groups.';

create table if not exists world360.indicator (
    code        text primary key,
    name_en     text not null,
    name_he     text,
    unit        text,
    topic       text,
    source      text not null,
    value_min   double precision,
    value_max   double precision,
    updated_at  timestamptz not null default now()
);
comment on table world360.indicator is 'Catalogue of the measures the pipeline collects, with the unit and the plausible range.';

create table if not exists world360.etl_run (
    run_id          bigserial primary key,
    started_at      timestamptz not null,
    finished_at     timestamptz,
    status          text not null,
    rows_loaded     integer,
    countries       integer,
    indicators      integer,
    checks_passed   integer,
    checks_warned   integer,
    checks_failed   integer,
    detail          jsonb
);
comment on table world360.etl_run is 'One row per pipeline run: when it ran, what it loaded, how validation went.';

create table if not exists world360.observation (
    iso3            text not null references world360.country (iso3),
    indicator_code  text not null references world360.indicator (code),
    year            smallint not null,
    value           double precision not null,
    source          text not null,
    run_id          bigint references world360.etl_run (run_id),
    primary key (iso3, indicator_code, year)
);
comment on table world360.observation is 'One row per country, indicator and completed calendar year. Missing values are absent, never zero.';
create index if not exists observation_indicator_year_idx on world360.observation (indicator_code, year);

create table if not exists world360.data_quality_check (
    run_id      bigint not null references world360.etl_run (run_id) on delete cascade,
    check_name  text not null,
    family      text not null,
    status      text not null,
    blocking    boolean not null default true,
    metric      double precision,
    detail      text,
    findings    jsonb,
    primary key (run_id, check_name)
);
comment on table world360.data_quality_check is 'Validation results per run; the dashboard reads the newest run to show data health.';

create table if not exists world360.oecd_membership (
    iso3          text primary key references world360.country (iso3),
    country_name  text,
    is_oecd       text not null check (is_oecd in ('OECD', 'Non-OECD')),
    verified_on   date not null,
    source        text not null
);
comment on table world360.oecd_membership is 'OECD flag per country, pinned from the official member list and cross-checked against warehouse.oecd_membership on every run.';

create table if not exists world360.source_snapshot (
    source          text not null,
    dataset         text not null,
    indicator_code  text not null,
    fetched_at      timestamptz not null,
    publisher_note  text,
    source_url      text,
    row_count       integer,
    primary key (source, dataset, indicator_code, fetched_at)
);
comment on table world360.source_snapshot is 'Provenance: which publisher file each indicator came from and when we read it.';
