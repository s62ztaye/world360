"""WHO Global Health Observatory OData API - free, no API key.

The GHO API is OData; a full indicator dump is one call and is small enough
(one row per country-year) to read in a single request.
"""
from __future__ import annotations

import logging
from typing import Any, Iterable

from ..config import WHO_BASE
from .http import get_json

log = logging.getLogger(__name__)


def fetch_indicator(code: str, year_min: int, year_max: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    payload = get_json(
        f"{WHO_BASE}/{code}",
        {"$filter": (f"SpatialDimType eq 'COUNTRY' and Dim1 eq 'SEX_BTSX' "
                     f"and TimeDim ge {year_min} and TimeDim le {year_max}")},
        timeout=120,
    )
    rows = payload.get("value", []) if isinstance(payload, dict) else []
    meta = {"total": len(rows), "source": "who-gho", "indicator": code}
    log.info("who %s: %s rows", code, len(rows))
    return rows, meta


def iter_observations(rows: Iterable[dict[str, Any]]) -> Iterable[tuple[str, int, float]]:
    for row in rows:
        iso3 = row.get("SpatialDim")
        year = row.get("TimeDim")
        value = row.get("NumericValue")
        if not iso3 or year is None or value is None:
            continue
        try:
            yield str(iso3), int(year), float(value)
        except (TypeError, ValueError):
            continue
