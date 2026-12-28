"""Unit tests for the pure parts of the pipeline: transform and validation.

They run without network access and without a database, so CI can always run
them before the refresh step.
"""
import datetime as dt

from etl import config
from etl.transform import build_countries, build_country_year, build_facts
from etl.validate import check_plausibility, check_structure, check_reconciliation


def _country(iso3, region_id="LCN", name=None):
    return {
        "id": iso3,
        "iso2Code": iso3[:2],
        "name": name or iso3,
        "region": {"id": region_id, "value": "Latin America & Caribbean"},
        "incomeLevel": {"id": "HIC", "value": "High income"},
        "lendingType": {"id": "LNX", "value": "Not classified"},
        "capitalCity": "Capital",
        "longitude": "1.5",
        "latitude": "-2.5",
    }


def test_build_countries_flags_aggregates():
    rows = [_country("ISR"), _country("WLD", region_id="NA"), _country("LCN", region_id="NA")]
    countries = build_countries(rows)
    assert len(countries) == 3
    real = [c for c in countries if not c["is_aggregate"]]
    assert [c["iso3"] for c in real] == ["ISR"]
    assert countries[0]["latitude"] == -2.5


def test_build_facts_drops_aggregates_and_out_of_range():
    observations = {
        "SP.POP.TOTL": [("ISR", 2020, 9_000_000.0), ("WLD", 2020, 7_000_000_000.0)],
        "SP.DYN.LE00.IN": [("ISR", 2020, 82.5), ("ISR", 2021, 500.0)],
    }
    facts = build_facts(observations, {"ISR"})
    assert ("ISR", "SP.POP.TOTL", 2020, 9_000_000.0) in facts
    assert all(f[0] == "ISR" for f in facts)
    assert not any(f[3] == 500.0 for f in facts), "out-of-range value must be dropped"


def test_build_country_year_pivots_and_scales_gdp():
    facts = [("ISR", "NY.GDP.MKTP.CD", 2024, 5.4e11), ("ISR", "SP.POP.TOTL", 2024, 1e7)]
    wide = build_country_year(facts, ["NY.GDP.MKTP.CD", "SP.POP.TOTL"])
    assert len(wide) == 1
    row = wide[0]
    assert row["gdp_bn"] == 540.0
    assert row["SP.POP.TOTL"] == 1e7


def test_structure_checks_catch_duplicate_keys():
    countries = [{"iso3": "ISR", "is_aggregate": False} for _ in range(2)]
    report = check_structure(countries, [("ISR", "SP.POP.TOTL", 2020, 1.0)])
    names = {r.name: r.status for r in report.results}
    assert names["country_iso3_unique"] == "fail"
    assert names["fact_key_unique"] == "pass"


def test_plausibility_flags_impossible_percentage():
    report = check_plausibility([("ISR", "SP.URB.TOTL.IN.ZS", 2020, 140.0)])
    assert any(r.name == "value_ranges" and r.status == "fail" for r in report.results)


def test_reconciliation_matches_pinned_reference_value():
    facts = [(r["iso3"], r["code"], r["year"], r["value"]) for r in config.REFERENCE_VALUES]
    report = check_reconciliation(facts)
    tripwire = [r for r in report.results if r.name == "official_tripwires"][0]
    assert tripwire.status == "pass", tripwire.detail


def test_reconciliation_flags_a_drifted_value():
    ref = config.REFERENCE_VALUES[0]
    facts = [(ref["iso3"], ref["code"], ref["year"], ref["value"] * 1.05)]
    report = check_reconciliation(facts)
    tripwire = [r for r in report.results if r.name == "official_tripwires"][0]
    assert tripwire.status == "warn"
    issues = {row["issue"] for row in tripwire.rows}
    assert any(issue.startswith("drift") for issue in issues), issues


def test_year_window_excludes_the_current_year():
    assert config.YEAR_MAX == dt.date.today().year - 1
