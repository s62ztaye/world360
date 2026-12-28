"""Turn raw publisher payloads into the warehouse shape.

Two outputs:
  * countries  - one row per economy, the reference dimension
  * facts      - one row per (country, indicator, year) observation

Nothing is invented here. Rows whose publisher value is missing stay missing;
the warehouse keeps NULL rather than a zero so that a gap never looks like a
real measurement.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any, Iterable

from .config import INDICATORS, Indicator

log = logging.getLogger(__name__)

# The World Bank marks groups of countries (regions, income bands, "World")
# with the region id "NA". They must never sit next to countries in a panel.
AGGREGATE_REGION_IDS = {"NA", ""}


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def build_countries(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    countries: list[dict[str, Any]] = []
    for row in rows:
        iso3 = _clean(row.get("id"))
        if not iso3:
            continue
        region = row.get("region") or {}
        income = row.get("incomeLevel") or {}
        lending = row.get("lendingType") or {}
        region_id = _clean(region.get("id")) or ""
        is_aggregate = region_id in AGGREGATE_REGION_IDS
        countries.append({
            "iso3": iso3,
            "iso2": _clean(row.get("iso2Code")),
            "country_name": _clean(row.get("name")) or iso3,
            "region": _clean(region.get("value")),
            "income_level": _clean(income.get("value")),
            "lending_type": _clean(lending.get("value")),
            "capital": _clean(row.get("capitalCity")),
            "latitude": _to_float(row.get("latitude")),
            "longitude": _to_float(row.get("longitude")),
            "is_aggregate": is_aggregate,
        })
    log.info("countries: %s rows (%s real countries, %s aggregates)", len(countries),
             sum(1 for c in countries if not c["is_aggregate"]),
             sum(1 for c in countries if c["is_aggregate"]))
    return countries


def _to_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def build_facts(observations: dict[str, Iterable[tuple[str, int, float]]],
                country_iso3: set[str]) -> list[tuple]:
    """Flatten per-indicator observations into fact rows.

    Aggregates and unknown economies are dropped here; every drop is counted
    and logged so the run report can explain the difference between what the
    publisher sent and what the warehouse holds.
    """
    by_code: dict[str, Indicator] = {ind.code: ind for ind in INDICATORS}
    facts: list[tuple] = []
    dropped_aggregate = 0
    dropped_out_of_range = 0
    for code, rows in observations.items():
        ind = by_code.get(code)
        if ind is None:
            raise KeyError(f"indicator {code} is not in the catalogue")
        for iso3, year, value in rows:
            if iso3 not in country_iso3:
                dropped_aggregate += 1
                continue
            if ind.value_min is not None and value < ind.value_min:
                dropped_out_of_range += 1
                continue
            if ind.value_max is not None and value > ind.value_max:
                dropped_out_of_range += 1
                continue
            facts.append((iso3, code, year, value))
    log.info("facts: %s rows (dropped %s aggregate/unknown, %s out of range)",
             len(facts), dropped_aggregate, dropped_out_of_range)
    return facts


def build_country_year(facts: Iterable[tuple], indicator_codes: list[str]) -> list[dict[str, Any]]:
    """Pivot the long facts into one wide row per (country, year).

    The wide table is what the dashboard reads; it keeps the pipeline honest
    about missing values because a missing measure is NULL, never 0.
    """
    wide: dict[tuple[str, int], dict[str, Any]] = {}
    for iso3, code, year, value in facts:
        key = (iso3, year)
        row = wide.get(key)
        if row is None:
            row = {"iso3": iso3, "year": year}
            wide[key] = row
        row[code] = value
    rows = []
    for (iso3, year), row in wide.items():
        row["gdp_bn"] = (row.get("NY.GDP.MKTP.CD") / 1e9) if row.get("NY.GDP.MKTP.CD") is not None else None
        rows.append(row)
    log.info("country_year: %s rows", len(rows))
    return sorted(rows, key=lambda r: (r["iso3"], r["year"]))


def wide_columns(indicator_codes: Iterable[str]) -> list[str]:
    """Column list for the wide table, in catalogue order."""
    return ["iso3", "year", *indicator_codes, "gdp_bn"]


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
