#!/usr/bin/env python3
"""World360 ETL entry point.

    python -m etl.run --dry-run          # fetch + validate, write nothing to the database
    python -m etl.run                    # fetch + validate + load (needs DATABASE_URL)
    python -m etl.run --report out.json  # also write a machine-readable run report

Exit code 0 means the warehouse was refreshed and every blocking check passed.
Exit code 1 means a blocking check failed and nothing was written.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import sys
import tempfile
from pathlib import Path

from . import config
from .sources import who, worldbank
from .transform import build_countries, build_country_year, build_facts, utcnow
from .validate import (check_coverage, check_plausibility, check_reconciliation,
                       check_structure, gap_report, merge)

log = logging.getLogger("world360")


def configure_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def fetch_all(cache_dir: Path | None) -> tuple[list[dict], dict[str, list], dict[str, dict], list[dict]]:
    """Read every source. With cache_dir, raw payloads are reused when present."""
    countries, country_meta = worldbank.fetch_countries()
    observations: dict[str, list] = {}
    metas: dict[str, dict] = {}
    snapshots: list[dict] = []

    def cached(name: str, loader):
        if cache_dir is None:
            return loader()
        path = cache_dir / f"{name}.json"
        if path.exists():
            log.info("using cached payload %s", path.name)
            return json.loads(path.read_text())
        payload = loader()
        path.write_text(json.dumps(payload))
        return payload

    for ind in config.WORLD_BANK_INDICATORS:
        rows, meta = cached(f"wb_{ind.code}", lambda i=ind: worldbank.fetch_indicator(i.code, config.YEAR_MIN, config.YEAR_MAX))
        observations[ind.code] = list(worldbank.iter_observations(rows))
        metas[ind.code] = meta
        snapshots.append({
            "source": "worldbank", "dataset": "WDI", "indicator_code": ind.code,
            "fetched_at": utcnow(), "publisher_note": str(meta.get("lastupdated") or ""),
            "source_url": f"{config.WORLD_BANK_BASE}/country/all/indicator/{ind.code}",
            "row_count": len(rows),
        })

    for ind in config.WHO_INDICATORS:
        rows, meta = cached(f"who_{ind.code}", lambda i=ind: who.fetch_indicator(i.code, config.YEAR_MIN, config.YEAR_MAX))
        observations[ind.code] = list(who.iter_observations(rows))
        metas[ind.code] = meta
        snapshots.append({
            "source": "who", "dataset": "GHO", "indicator_code": ind.code,
            "fetched_at": utcnow(), "publisher_note": str(meta.get("total")),
            "source_url": f"{config.WHO_BASE}/{ind.code}", "row_count": len(rows),
        })
    return countries, observations, metas, snapshots


def build_cross_source(observations: dict[str, list]) -> dict[str, dict[int, float]]:
    """WHO life expectancy by country-year, for the reconciliation check."""
    out: dict[str, dict[int, float]] = {}
    for iso3, year, value in observations.get("WHOSIS_000001", []):
        out.setdefault(iso3, {})[year] = value
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="World360 ETL")
    parser.add_argument("--dry-run", action="store_true", help="do not touch the database")
    parser.add_argument("--cache-dir", type=Path, default=None,
                        help="reuse raw source payloads from this directory")
    parser.add_argument("--save-cache", type=Path, default=None,
                        help="write the raw source payloads here for later re-use")
    parser.add_argument("--report", type=Path, default=None, help="write a JSON run report")
    parser.add_argument("--force", action="store_true",
                        help="load even when a blocking check fails (not for scheduled runs)")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args(argv)
    configure_logging(args.verbose)

    started = utcnow()
    log.info("World360 ETL start %s | years %s-%s | %s indicators",
             started.isoformat(), config.YEAR_MIN, config.YEAR_MAX, len(config.INDICATORS))

    cache = args.save_cache
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
    countries_raw, observations, metas, snapshots = fetch_all(args.cache_dir or cache)

    countries = build_countries(countries_raw)
    real = {c["iso3"] for c in countries if not c["is_aggregate"]}
    facts = build_facts(observations, real)
    codes = [i.code for i in config.INDICATORS]

    report = merge(
        check_structure(countries, facts),
        check_coverage(facts, codes),
        check_plausibility(facts),
        check_reconciliation(facts, build_cross_source(observations)),
    )
    log.info("validation: %s", report.summary())

    wide = build_country_year(facts, codes)
    payload = {
        "started_at": started.isoformat(),
        "year_window": [config.YEAR_MIN, config.YEAR_MAX],
        "countries": len(real),
        "facts": len(facts),
        "wide_rows": len(wide),
        "validation": [
            {"name": r.name, "family": r.family, "status": r.status, "blocking": r.blocking,
             "detail": r.detail, "metric": r.metric} for r in report.results
        ],
        "coverage": gap_report(facts, codes),
        "sources": [{k: (v.isoformat() if isinstance(v, dt.datetime) else v) for k, v in s.items()}
                    for s in snapshots],
    }

    if args.dry_run:
        log.info("dry run: nothing written to the database")
        if args.report:
            args.report.write_text(json.dumps(payload, indent=2))
        return 0 if report.ok else 1

    if not report.ok and not args.force:
        log.error("blocking validation failure: %s", ", ".join(r.name for r in report.failed))
        log.error("nothing was written; fix the source or re-run with --force")
        if args.report:
            args.report.write_text(json.dumps(payload, indent=2))
        return 1

    from . import load as loader  # imported late so --dry-run works without a driver

    dsn = loader.dsn_from_env()
    conn = loader.connect(dsn)
    try:
        loader.apply_sql_files(conn, ["001_world360_schema.sql", "002_world360_views.sql"])
        run_id = loader.start_run(conn, started)
        try:
            counts = loader.load(conn, run_id, countries, facts, report, snapshots)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        loader.finish_run(conn, run_id, utcnow(), "success", counts, report)
        payload["run_id"] = run_id
        payload["loaded"] = counts
        log.info("loaded run_id=%s rows=%s countries=%s indicators=%s",
                 run_id, counts["rows_loaded"], counts["countries"], counts["indicators"])
    finally:
        conn.close()

    if args.report:
        args.report.write_text(json.dumps(payload, indent=2))
    log.info("World360 ETL done in %.1fs", (utcnow() - started).total_seconds())
    return 0


if __name__ == "__main__":
    sys.exit(main())
