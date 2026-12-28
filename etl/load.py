"""Load validated data into the World360 warehouse on Neon.

The load is one transaction: either the whole refresh lands or nothing does.
Rows go in through a temporary table and a single INSERT, so a re-run is
idempotent and a failed run never leaves a half-empty warehouse.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Iterable

import psycopg2
from psycopg2.extras import Json, execute_values

from .config import INDICATORS, OECD_MEMBERS, OECD_SOURCE_URL, OECD_VERIFIED_ON

log = logging.getLogger(__name__)
SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def dsn_from_env(var: str = "DATABASE_URL") -> str:
    url = os.environ.get(var)
    if not url:
        raise RuntimeError(
            f"{var} is not set. Locally: export {var}=postgresql://...; "
            "in GitHub Actions it comes from the repository secret."
        )
    # psycopg2 does not understand Neon's channel_binding parameter.
    return url.replace("&channel_binding=require", "").replace("?channel_binding=require&", "?")


def connect(dsn: str):
    conn = psycopg2.connect(dsn, connect_timeout=30, application_name="world360-etl")
    conn.autocommit = False
    return conn


def apply_sql_files(conn, names: Iterable[str]) -> None:
    with conn.cursor() as cur:
        for name in names:
            path = SQL_DIR / name
            log.info("applying %s", path.name)
            cur.execute(path.read_text(encoding="utf-8"))
    conn.commit()


def check_oecd_against_warehouse(cur, report) -> None:
    """Cross-check the pinned OECD list against warehouse.oecd_membership.

    That table belongs to another pipeline, so it is used as a second opinion
    only: if it disagrees, the run still loads and the difference is reported.
    """
    from .validate import PASS, WARN, CheckResult

    cur.execute("select to_regclass('warehouse.oecd_membership') is not null")
    if not cur.fetchone()[0]:
        report.add(CheckResult("oecd_list_matches_published", "reconciliation",
                               WARN, "warehouse.oecd_membership is not present; pinned list used alone",
                               blocking=False))
        return
    cur.execute("select country_code from warehouse.oecd_membership where is_member")
    theirs = {row[0] for row in cur.fetchall()}
    ours = set(OECD_MEMBERS)
    only_ours = sorted(ours - theirs)
    only_theirs = sorted(theirs - ours)
    ok = not only_ours and not only_theirs
    report.add(CheckResult(
        "oecd_list_matches_published", "reconciliation", PASS if ok else WARN,
        (f"{len(ours)} OECD members, identical to warehouse.oecd_membership"
         if ok else f"differs from warehouse.oecd_membership: only in pinned list {only_ours}, "
                    f"only in warehouse {only_theirs}"),
        blocking=False, metric=len(ours),
        rows=[{"only_in_pinned": c} for c in only_ours] + [{"only_in_warehouse": c} for c in only_theirs],
    ))


def start_run(conn, started_at) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "insert into world360.etl_run (started_at, status) values (%s, 'running') returning run_id",
            (started_at,),
        )
        run_id = cur.fetchone()[0]
    conn.commit()
    log.info("run_id=%s", run_id)
    return run_id


def load(conn, run_id: int, countries: list[dict], facts: list[tuple],
         report, snapshots: list[dict]) -> dict[str, Any]:
    """Replace the observation and dimension content in one transaction."""
    codes = {i.code: i for i in INDICATORS}
    with conn.cursor() as cur:
        execute_values(
            cur,
            """insert into world360.country
                   (iso3, iso2, country_name, region, income_level, lending_type, capital,
                    latitude, longitude, is_aggregate, updated_at)
               values %s
               on conflict (iso3) do update set
                   iso2 = excluded.iso2, country_name = excluded.country_name,
                   region = excluded.region, income_level = excluded.income_level,
                   lending_type = excluded.lending_type, capital = excluded.capital,
                   latitude = excluded.latitude, longitude = excluded.longitude,
                   is_aggregate = excluded.is_aggregate, updated_at = now()""",
            [(c["iso3"], c["iso2"], c["country_name"], c["region"], c["income_level"],
              c["lending_type"], c["capital"], c["latitude"], c["longitude"], c["is_aggregate"])
             for c in countries],
            template="(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now())",
            page_size=1000,
        )
        execute_values(
            cur,
            """insert into world360.indicator
                   (code, name_en, name_he, unit, topic, source, value_min, value_max, updated_at)
               values %s
               on conflict (code) do update set
                   name_en = excluded.name_en, name_he = excluded.name_he, unit = excluded.unit,
                   topic = excluded.topic, source = excluded.source,
                   value_min = excluded.value_min, value_max = excluded.value_max,
                   updated_at = now()""",
            [(i.code, i.name_en, i.name_he, i.unit, i.topic, i.source, i.value_min, i.value_max)
             for i in INDICATORS],
            template="(%s,%s,%s,%s,%s,%s,%s,%s,now())",
        )

        cur.execute("create temp table _obs (like world360.observation) on commit drop")
        execute_values(
            cur,
            "insert into _obs (iso3, indicator_code, year, value, source, run_id) values %s",
            [(iso3, code, year, value, codes[code].source, run_id)
             for iso3, code, year, value in facts],
            page_size=5000,
        )
        # TRUNCATE rather than DELETE: the table is fully rewritten every run,
        # so this hands the old file back to storage instead of leaving dead
        # tuples that a free Neon branch cannot afford.
        cur.execute("truncate world360.observation")
        cur.execute("""insert into world360.observation (iso3, indicator_code, year, value, source, run_id)
                       select iso3, indicator_code, year, value, source, run_id from _obs""")

        # OECD flag: pinned list in code, written next to the country dimension
        execute_values(
            cur,
            """insert into world360.oecd_membership (iso3, country_name, is_oecd, verified_on, source)
               values %s
               on conflict (iso3) do update set
                   country_name = excluded.country_name, is_oecd = excluded.is_oecd,
                   verified_on = excluded.verified_on, source = excluded.source""",
            [(c["iso3"], c["country_name"],
              "OECD" if c["iso3"] in OECD_MEMBERS else "Non-OECD",
              OECD_VERIFIED_ON, OECD_SOURCE_URL) for c in countries],
            page_size=500,
        )
        check_oecd_against_warehouse(cur, report)

        execute_values(
            cur,
            """insert into world360.source_snapshot
                   (source, dataset, indicator_code, fetched_at, publisher_note, source_url, row_count)
               values %s on conflict do nothing""",
            [(s["source"], s["dataset"], s["indicator_code"], s["fetched_at"],
              s.get("publisher_note"), s.get("source_url"), s.get("row_count")) for s in snapshots],
            page_size=500,
        )

        execute_values(
            cur,
            """insert into world360.data_quality_check
                   (run_id, check_name, family, status, blocking, metric, detail, findings)
               values %s
               on conflict (run_id, check_name) do update set
                   status = excluded.status, metric = excluded.metric,
                   detail = excluded.detail, findings = excluded.findings""",
            [(run_id, r.name, r.family, r.status, r.blocking, r.metric, r.detail,
              Json(r.rows[:200]) if r.rows else None) for r in report.results],
            page_size=200,
        )

        counts: dict[str, Any] = {}
        cur.execute("select count(*) from world360.observation")
        counts["rows_loaded"] = cur.fetchone()[0]
        cur.execute("select count(*) from world360.country where not is_aggregate")
        counts["countries"] = cur.fetchone()[0]
        cur.execute("select count(*) from world360.indicator")
        counts["indicators"] = cur.fetchone()[0]
    return counts


def finish_run(conn, run_id: int, finished_at, status: str, counts: dict, report) -> None:
    passed = sum(1 for r in report.results if r.status == "pass")
    warned = sum(1 for r in report.results if r.status == "warn")
    failed = sum(1 for r in report.results if r.status == "fail")
    with conn.cursor() as cur:
        cur.execute(
            """update world360.etl_run set finished_at = %s, status = %s, rows_loaded = %s,
                      countries = %s, indicators = %s, checks_passed = %s, checks_warned = %s,
                      checks_failed = %s, detail = %s
               where run_id = %s""",
            (finished_at, status, counts.get("rows_loaded"), counts.get("countries"),
             counts.get("indicators"), passed, warned, failed,
             Json({"summary": report.summary()}), run_id),
        )
    conn.commit()
