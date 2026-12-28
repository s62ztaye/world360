"""World Bank Indicators API (api.worldbank.org) - free, no API key.

Two endpoints are used:
  * /v2/country                     country reference data (region, income, capital, coordinates)
  * /v2/country/all/indicator/{code} the annual series for one indicator
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from ..config import WORLD_BANK_BASE
from .http import get_json

log = logging.getLogger(__name__)

PAGE_SIZE = 20000


def fetch_countries() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return (rows, meta) for every economy the World Bank publishes."""
    payload = get_json(f"{WORLD_BANK_BASE}/country", {"format": "json", "per_page": 400})
    meta, rows = payload[0], payload[1] or []
    log.info("worldbank countries: %s rows, last updated %s", len(rows), meta.get("lastupdated"))
    return rows, meta


def fetch_indicator(code: str, year_min: int, year_max: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return (rows, meta) for one indicator over the requested year window.

    Rows are returned as the API sends them; nothing is filtered here so that
    the validation layer can see exactly what the publisher reported.
    """
    rows: list[dict[str, Any]] = []
    page = 1
    meta: dict[str, Any] = {}
    while True:
        payload = get_json(
            f"{WORLD_BANK_BASE}/country/all/indicator/{code}",
            {"format": "json", "per_page": PAGE_SIZE, "page": page,
             "date": f"{year_min}:{year_max}"},
        )
        if not isinstance(payload, list) or len(payload) < 2:
            raise RuntimeError(f"unexpected World Bank payload for {code}: {str(payload)[:200]}")
        meta = payload[0]
        chunk = payload[1] or []
        rows.extend(chunk)
        if page >= int(meta.get("pages", 1)) or not chunk:
            break
        page += 1
    log.info("worldbank %s: %s rows (%s non-null), last updated %s", code, len(rows),
             sum(1 for r in rows if r.get("value") is not None), meta.get("lastupdated"))
    return rows, meta


def iter_observations(rows: Iterable[dict[str, Any]]) -> Iterable[tuple[str, int, float]]:
    """Yield (iso3, year, value) for rows that carry a numeric observation."""
    for row in rows:
        value = row.get("value")
        iso3 = row.get("countryiso3code") or (row.get("country") or {}).get("id")
        if value is None or not iso3:
            continue
        try:
            year = int(row["date"])
        except (KeyError, TypeError, ValueError):
            continue
        yield iso3, year, float(value)
