"""Validation and source reconciliation.

Every run produces a list of check results. The run is marked failed when a
blocking check fails, and the results are written to the warehouse so the
dashboard can show the health of the data it is displaying.

Check families
  structure  - keys, uniqueness, referential integrity
  coverage   - how many countries/years each indicator really covers
  plausibility - values inside the range the publisher's definition implies
  freshness  - the newest year we hold, against the publisher's own last update
  reconciliation - our numbers against the publisher's own API and against a
                   second official publisher (WHO), plus hand-checked
                   tripwire values
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Iterable

from .config import (CROSS_SOURCE_TOLERANCE_YEARS, INDICATORS, MAX_STALENESS_YEARS,
                     MIN_COUNTRIES_PER_INDICATOR, REFERENCE_VALUES, YEAR_MAX)

log = logging.getLogger(__name__)

PASS, WARN, FAIL = "pass", "warn", "fail"


@dataclass
class CheckResult:
    name: str
    family: str
    status: str
    detail: str
    blocking: bool = True
    metric: float | None = None
    rows: list[dict[str, Any]] = field(default_factory=list)

    def as_row(self) -> tuple:
        return (self.name, self.family, self.status, self.blocking, self.metric, self.detail)


@dataclass
class ValidationReport:
    results: list[CheckResult] = field(default_factory=list)

    def add(self, result: CheckResult) -> None:
        self.results.append(result)
        log.info("check %-42s %-4s %s", result.name, result.status.upper(), result.detail)

    @property
    def failed(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == FAIL and r.blocking]

    @property
    def ok(self) -> bool:
        return not self.failed

    def summary(self) -> str:
        counts = {s: sum(1 for r in self.results if r.status == s) for s in (PASS, WARN, FAIL)}
        return (f"{counts[PASS]} passed, {counts[WARN]} warnings, {counts[FAIL]} failed "
                f"({len(self.failed)} blocking)")


def check_structure(countries: list[dict], facts: list[tuple]) -> ValidationReport:
    report = ValidationReport()
    iso3 = [c["iso3"] for c in countries]
    dupes = {i for i in iso3 if iso3.count(i) > 1}
    report.add(CheckResult("country_iso3_unique", "structure",
                           FAIL if dupes else PASS,
                           f"{len(dupes)} duplicate iso3 codes" if dupes else f"{len(iso3)} unique iso3 codes"))

    real = {c["iso3"] for c in countries if not c["is_aggregate"]}
    report.add(CheckResult("countries_present", "structure",
                           PASS if len(real) >= 190 else FAIL,
                           f"{len(real)} real countries in the dimension", metric=len(real)))

    keys = [(f[0], f[1], f[2]) for f in facts]
    dup_keys = len(keys) - len(set(keys))
    report.add(CheckResult("fact_key_unique", "structure",
                           FAIL if dup_keys else PASS,
                           f"{dup_keys} duplicate (iso3, indicator, year) keys"))

    orphans = {f[0] for f in facts} - real
    report.add(CheckResult("fact_country_fk", "structure",
                           FAIL if orphans else PASS,
                           f"{len(orphans)} fact rows point at no real country"))

    bad_years = [f for f in facts if not (1990 <= f[2] <= YEAR_MAX)]
    report.add(CheckResult("fact_year_window", "structure",
                           FAIL if bad_years else PASS,
                           f"{len(bad_years)} rows outside 1990-{YEAR_MAX} "
                           f"(future or forecast years are excluded by design)"))
    return report


def check_coverage(facts: Iterable[tuple], codes: list[str]) -> ValidationReport:
    report = ValidationReport()
    per_code: dict[str, set[str]] = {c: set() for c in codes}
    years: dict[str, set[int]] = {c: set() for c in codes}
    for iso3, code, year, _ in facts:
        if code in per_code:
            per_code[code].add(iso3)
            years[code].add(year)

    thin = {c: len(v) for c, v in per_code.items() if len(v) < MIN_COUNTRIES_PER_INDICATOR}
    report.add(CheckResult("indicator_country_coverage", "coverage",
                           WARN if thin else PASS,
                           f"{len(thin)} indicators below {MIN_COUNTRIES_PER_INDICATOR} countries: "
                           f"{', '.join(f'{k}={v}' for k, v in sorted(thin.items())) or 'none'}",
                           blocking=False,
                           rows=[{"indicator": k, "countries": v} for k, v in sorted(thin.items())]))

    empty = [c for c, v in per_code.items() if not v]
    report.add(CheckResult("indicator_not_empty", "coverage",
                           FAIL if empty else PASS,
                           f"empty indicators: {', '.join(empty) or 'none'}"))

    stale = {c: max(v) for c, v in years.items() if v and max(v) < YEAR_MAX - MAX_STALENESS_YEARS}
    report.add(CheckResult("indicator_freshness", "freshness",
                           WARN if stale else PASS,
                           f"newest year per indicator lags {YEAR_MAX}: "
                           f"{', '.join(f'{k}={v}' for k, v in sorted(stale.items())) or 'none'}",
                           blocking=False,
                           rows=[{"indicator": k, "newest_year": v} for k, v in sorted(stale.items())]))

    newest = max((max(v) for v in years.values() if v), default=0)
    report.add(CheckResult("panel_newest_year", "freshness",
                           PASS if newest >= YEAR_MAX - MAX_STALENESS_YEARS else WARN,
                           f"newest year in the panel is {newest} (expected {YEAR_MAX})",
                           blocking=False, metric=newest))
    return report


def check_plausibility(facts: Iterable[tuple]) -> ValidationReport:
    report = ValidationReport()
    by_code = {i.code: i for i in INDICATORS}
    offenders: list[dict[str, Any]] = []
    for iso3, code, year, value in facts:
        ind = by_code[code]
        if ind.value_min is not None and value < ind.value_min:
            offenders.append({"iso3": iso3, "indicator": code, "year": year, "value": value, "bound": "min"})
        if ind.value_max is not None and value > ind.value_max:
            offenders.append({"iso3": iso3, "indicator": code, "year": year, "value": value, "bound": "max"})
    report.add(CheckResult("value_ranges", "plausibility",
                           FAIL if offenders else PASS,
                           f"{len(offenders)} values outside the range the definition allows",
                           rows=offenders[:50]))
    return report


def check_reconciliation(facts: list[tuple], cross_source: dict[str, dict[int, float]] | None = None) -> ValidationReport:
    """Compare the warehouse against the publisher and a second publisher."""
    report = ValidationReport()
    index = {(iso3, code, year): value for iso3, code, year, value in facts}

    mismatches: list[dict[str, Any]] = []
    for ref in REFERENCE_VALUES:
        key = (ref["iso3"], ref["code"], ref["year"])
        actual = index.get(key)
        if actual is None:
            mismatches.append({"check": "tripwire", **ref, "actual": None, "issue": "missing"})
            continue
        drift = abs(actual - ref["value"]) / abs(ref["value"]) if ref["value"] else 0
        if drift > ref["tolerance"]:
            mismatches.append({"check": "tripwire", **ref, "actual": actual,
                               "issue": f"drift {drift:.4%} above tolerance {ref['tolerance']:.2%}"})
    # Tripwires are a smoke alarm, not a gate: a publisher revision moves the
    # published number and must not stop the weekly refresh. A drift is
    # reported, and a person confirms whether it is a revision or a bug.
    report.add(CheckResult("official_tripwires", "reconciliation",
                           WARN if mismatches else PASS,
                           f"{len(mismatches)} of {len(REFERENCE_VALUES)} reference values differ from "
                           f"the pinned World Bank values (revision or pipeline bug - check by hand)",
                           blocking=False, rows=mismatches))

    if cross_source:
        diffs: list[dict[str, Any]] = []
        checked = 0
        for iso3, series in cross_source.items():
            for year, who_value in series.items():
                wb_value = index.get((iso3, "SP.DYN.LE00.IN", year))
                if wb_value is None:
                    continue
                checked += 1
                if abs(wb_value - who_value) > CROSS_SOURCE_TOLERANCE_YEARS:
                    diffs.append({"iso3": iso3, "year": year, "worldbank": wb_value, "who": who_value})
        report.add(CheckResult("worldbank_vs_who", "reconciliation",
                               WARN if diffs else PASS,
                               f"{len(diffs)} of {checked} country-years differ by more than "
                               f"{CROSS_SOURCE_TOLERANCE_YEARS} years of life expectancy",
                               blocking=False, rows=diffs[:50], metric=len(diffs)))
    return report


def gap_report(facts: Iterable[tuple], codes: list[str]) -> list[dict[str, Any]]:
    """Per indicator: how many countries report each year, for the dashboard."""
    grid: dict[tuple[str, int], int] = {}
    for _iso3, code, year, _value in facts:
        grid[(code, year)] = grid.get((code, year), 0) + 1
    out = []
    for code in codes:
        years = sorted(y for (c, y) in grid if c == code)
        for year in years:
            out.append({"indicator": code, "year": year, "countries_reporting": grid[(code, year)]})
    return out


def merge(*reports: ValidationReport) -> ValidationReport:
    combined = ValidationReport()
    for report in reports:
        combined.results.extend(report.results)
    return combined
