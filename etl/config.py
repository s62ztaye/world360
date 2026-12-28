"""Catalogue of sources and indicators for the World360 warehouse.

Everything the pipeline collects is declared here so that the dashboard, the
KNIME workflow and the documentation all describe the same set of measures.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

# --- time window -----------------------------------------------------------
# Only completed calendar years are ingested. The World Bank publishes a year
# once the majority of reporters have filed, so the current year is never
# treated as an actual value; it is picked up by the next scheduled run.
YEAR_MIN = 1990
YEAR_MAX = dt.date.today().year - 1

# --- indicator catalogue ---------------------------------------------------
@dataclass(frozen=True)
class Indicator:
    code: str
    name_en: str
    name_he: str
    unit: str
    topic: str
    source: str = "worldbank"
    value_min: float | None = None
    value_max: float | None = None


WORLD_BANK_INDICATORS: tuple[Indicator, ...] = (
    # Economy
    Indicator("NY.GDP.MKTP.CD", "GDP, current US$", 'תמ"ג, דולר שוטף', "US$", "Economy", value_min=0),
    Indicator("NY.GDP.PCAP.CD", "GDP per capita, current US$", 'תמ"ג לנפש, דולר שוטף', "US$", "Economy", value_min=0),
    Indicator("NY.GDP.MKTP.KD.ZG", "GDP growth, annual %", 'צמיחת תמ"ג, % שנתי', "%", "Economy", value_min=-100, value_max=200),
    Indicator("FP.CPI.TOTL.ZG", "Inflation, consumer prices, annual %", "אינפלציה, % שנתי", "%", "Economy", value_min=-100, value_max=100000),
    Indicator("NE.TRD.GNFS.ZS", "Trade, % of GDP", 'סחר חוץ, % מהתמ"ג', "%", "Economy", value_min=0, value_max=1000),
    Indicator("BX.KLT.DINV.WD.GD.ZS", "Foreign direct investment, net inflows, % of GDP", 'השקעות זרות ישירות, % מהתמ"ג', "%", "Economy", value_min=-200, value_max=500),
    # Labour and society
    Indicator("SL.UEM.TOTL.ZS", "Unemployment, total, % of labour force", "אבטלה, % מכוח העבודה", "%", "Society", value_min=0, value_max=100),
    Indicator("SP.POP.TOTL", "Population, total", "אוכלוסייה, סה\"כ", "people", "Society", value_min=0),
    Indicator("SP.POP.GROW", "Population growth, annual %", "גידול אוכלוסייה, % שנתי", "%", "Society", value_min=-50, value_max=20),
    Indicator("SP.DYN.LE00.IN", "Life expectancy at birth, total", "תוחלת חיים בלידה", "years", "Society", value_min=15, value_max=100),
    Indicator("SP.DYN.TFRT.IN", "Fertility rate, births per woman", "שיעור פריון, לידות לאישה", "births per woman", "Society", value_min=0, value_max=12),
    Indicator("SP.URB.TOTL.IN.ZS", "Urban population, % of total", "אוכלוסייה עירונית, % מהכלל", "%", "Society", value_min=0, value_max=100),
    Indicator("SP.POP.65UP.TO.ZS", "Population aged 65+, % of total", "בני 65 ומעלה, % מהכלל", "%", "Society", value_min=0, value_max=100),
    Indicator("SH.DYN.MORT", "Under-5 mortality, per 1,000 live births", "תמותת ילדים עד גיל 5, ל-1,000 לידות", "per 1,000", "Society", value_min=0, value_max=400),
    Indicator("SH.XPD.CHEX.GD.ZS", "Current health expenditure, % of GDP", 'הוצאה לאומית לבריאות, % מהתמ"ג', "%", "Society", value_min=0, value_max=100),
    Indicator("SE.XPD.TOTL.GD.ZS", "Government expenditure on education, % of GDP", 'הוצאה ממשלתית לחינוך, % מהתמ"ג', "%", "Society", value_min=0, value_max=100),
    # Technology
    Indicator("IT.NET.USER.ZS", "Individuals using the Internet, % of population", "משתמשי אינטרנט, % מהאוכלוסייה", "%", "Technology", value_min=0, value_max=100),
    Indicator("IT.CEL.SETS.P2", "Mobile cellular subscriptions, per 100 people", "מנויי סלולר, ל-100 תושבים", "per 100", "Technology", value_min=0, value_max=500),
    # Energy and environment
    Indicator("EG.ELC.ACCS.ZS", "Access to electricity, % of population", "גישה לחשמל, % מהאוכלוסייה", "%", "Environment", value_min=0, value_max=100),
    Indicator("EG.USE.PCAP.KG.OE", "Energy use per capita, kg of oil equivalent", "צריכת אנרגיה לנפש, ק\"ג נפט שקול", "kg of oil eq.", "Environment", value_min=0),
    Indicator("AG.LND.FRST.ZS", "Forest area, % of land area", "שטח יער, % משטח היבשה", "%", "Environment", value_min=0, value_max=100),
    Indicator("EN.GHG.CO2.PC.CE.AR5", "CO2 emissions per capita, t CO2e", "פליטת CO2 לנפש, טון", "t CO2e", "Environment", value_min=0, value_max=100),
)

# A second official publisher, used to cross-check and to widen coverage.
WHO_INDICATORS: tuple[Indicator, ...] = (
    Indicator("WHOSIS_000001", "Life expectancy at birth (WHO GHO)", "תוחלת חיים בלידה (WHO)", "years",
              "Society", source="who", value_min=15, value_max=100),
    Indicator("WHOSIS_000002", "Healthy life expectancy at birth (WHO GHO)", "תוחלת חיים בריאה בלידה (WHO)", "years",
              "Society", source="who", value_min=15, value_max=100),
)

INDICATORS: tuple[Indicator, ...] = WORLD_BANK_INDICATORS + WHO_INDICATORS

WORLD_BANK_BASE = "https://api.worldbank.org/v2"
WHO_BASE = "https://ghoapi.azureedge.net/api"

# Reconciliation tripwires: values read from the official World Bank API on
# 2026-12-28 and pinned here. They never feed the warehouse; they only prove
# that what the pipeline loads is still what the publisher says.
REFERENCE_VALUES: tuple[dict, ...] = (
    {"source": "worldbank", "iso3": "USA", "code": "SP.POP.TOTL", "year": 2024, "value": 340003797.0, "tolerance": 0.0005},
    {"source": "worldbank", "iso3": "ISR", "code": "SP.POP.TOTL", "year": 2024, "value": 10002200.0, "tolerance": 0.0005},
    {"source": "worldbank", "iso3": "USA", "code": "NY.GDP.MKTP.CD", "year": 2024, "value": 29298013000000.0, "tolerance": 0.0005},
    {"source": "worldbank", "iso3": "CHN", "code": "NY.GDP.MKTP.CD", "year": 2024, "value": 18729668435848.0, "tolerance": 0.0005},
    {"source": "worldbank", "iso3": "ISR", "code": "NY.GDP.MKTP.CD", "year": 2024, "value": 542284494490.778, "tolerance": 0.0005},
)

# OECD membership, pinned from the official member list at
# https://www.oecd.org/en/about/members-partners.html (38 members, read 2026-12-28).
# It lives in code so a refresh never depends on another pipeline's table; the
# load cross-checks it against warehouse.oecd_membership when that table exists.
OECD_VERIFIED_ON = "2026-12-28"
OECD_SOURCE_URL = "https://www.oecd.org/en/about/members-partners.html"
OECD_MEMBERS: frozenset[str] = frozenset({
    "AUS", "AUT", "BEL", "CAN", "CHE", "CHL", "COL", "CRI", "CZE", "DEU",
    "DNK", "ESP", "EST", "FIN", "FRA", "GBR", "GRC", "HUN", "IRL", "ISL",
    "ISR", "ITA", "JPN", "KOR", "LTU", "LUX", "LVA", "MEX", "NLD", "NOR",
    "NZL", "POL", "PRT", "SVK", "SVN", "SWE", "TUR", "USA",
})

# Minimum expectations used by the validation layer.
MIN_COUNTRIES_PER_INDICATOR = 120
MAX_STALENESS_YEARS = 4
CROSS_SOURCE_TOLERANCE_YEARS = 1.5
