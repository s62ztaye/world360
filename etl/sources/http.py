"""Small HTTP helper: retries with backoff, hard timeouts, JSON only."""
from __future__ import annotations

import logging
import time
from typing import Any

import requests

log = logging.getLogger(__name__)

USER_AGENT = "world360-etl/1.0 (+https://github.com/s62ztaye/world360-knime)"
RETRY_STATUS = {429, 500, 502, 503, 504}


class SourceError(RuntimeError):
    """Raised when an upstream source cannot be read after retries."""


def get_json(url: str, params: dict[str, Any] | None = None, *, attempts: int = 4,
             timeout: int = 90) -> Any:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            resp = requests.get(url, params=params, timeout=timeout,
                                headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            if resp.status_code in RETRY_STATUS:
                raise SourceError(f"{resp.status_code} from {resp.url}")
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:  # noqa: BLE001 - re-raised below
            last_error = exc
            if attempt == attempts:
                break
            wait = min(2 ** attempt, 30)
            log.warning("fetch failed (%s/%s) %s: %s - retrying in %ss",
                        attempt, attempts, url, exc, wait)
            time.sleep(wait)
    raise SourceError(f"could not read {url}: {last_error}")
