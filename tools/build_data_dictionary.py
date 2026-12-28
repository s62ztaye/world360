#!/usr/bin/env python3
"""Generate docs/data-dictionary.md from the live catalog plus hand-written glosses.

    export DATABASE_URL='postgresql://...'
    python tools/build_data_dictionary.py

Structure (tables, views, columns, types, keys, row counts) is read from the
database, so the document cannot drift from reality. Meaning and unit are
hand-written below for the schema we own; for the older schemas the meaning
comes from a glossary of column names.
"""
from __future__ import annotations

import os
import sys
from collections import defaultdict

import psycopg2

SCHEMAS = ["world360", "public", "warehouse", "atlas", "world_bank"]

SCHEMA_NOTES = {
    "world360": "Owned by the pipeline, written by etl/load.py in one transaction per run. Everything a consumer should read lives here.",
    "public": "Dashboard surface. `world360_panel` is the legacy view kept so an existing report does not break; two demo tables are left over from the Neon starter project.",
    "warehouse": "Multi-source release warehouse built by earlier work: one array-packed fact table per release, exploded by the `fact` view into 63.8M values across 18 datasets.",
    "atlas": "A parallel fact model built by earlier work. Not read by the pipeline or the dashboard.",
    "world_bank": "A small earlier World Bank only build. Superseded by `world360`, kept for reference.",
}

# (unit, meaning_en, meaning_he, source) keyed by "table.column"
SPEC = {
    # world360.country
    "country.iso3": ("code", "ISO 3166-1 alpha-3 country code, as the publisher writes it", "קוד מדינה תלת-אותי לפי ISO 3166-1, כפי שהמפרסם כותב אותו", "World Bank country endpoint"),
    "country.iso2": ("code", "ISO 3166-1 alpha-2 code", "קוד מדינה דו-אותי", "World Bank country endpoint"),
    "country.country_name": ("text", "Country name in English", "שם המדינה באנגלית", "World Bank country endpoint"),
    "country.region": ("text", "World Bank region, empty for aggregates", "אזור לפי הבנק העולמי, ריק עבור אגרגטים", "World Bank country endpoint"),
    "country.income_level": ("text", "Low, lower middle, upper middle or high income", "רמת הכנסה: נמוכה, בינונית-נמוכה, בינונית-גבוהה, גבוהה", "World Bank country endpoint"),
    "country.lending_type": ("text", "IDA, IBRD, blend or not classified", "סוג הלוואה: IDA, IBRD, משולב או לא מסווג", "World Bank country endpoint"),
    "country.capital": ("text", "Capital city", "עיר הבירה", "World Bank country endpoint"),
    "country.latitude": ("degrees", "Latitude of the capital, for maps", "קו רוחב של הבירה, לשימוש במפות", "World Bank country endpoint"),
    "country.longitude": ("degrees", "Longitude of the capital, for maps", "קו אורך של הבירה, לשימוש במפות", "World Bank country endpoint"),
    "country.is_aggregate": ("boolean", "True for regional and income groups, false for countries", "אמת עבור אזורים וקבוצות הכנסה, שקר עבור מדינות", "derived at ingest"),
    "country.updated_at": ("timestamp", "When the row was last refreshed", "מתי השורה עודכנה לאחרונה", "pipeline"),
    # world360.indicator
    "indicator.code": ("code", "Publisher indicator code, for example NY.GDP.MKTP.CD", "קוד המדד אצל המפרסם, למשל NY.GDP.MKTP.CD", "etl/config.py"),
    "indicator.name_en": ("text", "Indicator name in English", "שם המדד באנגלית", "etl/config.py"),
    "indicator.name_he": ("text", "Indicator name in Hebrew", "שם המדד בעברית", "etl/config.py"),
    "indicator.unit": ("text", "Unit of the value: US$, %, years, people, t CO2e and so on", "יחידת הערך: דולר, אחוז, שנים, נפשות, טון CO2 ועוד", "etl/config.py"),
    "indicator.topic": ("text", "Economy, Society, Technology or Environment", "כלכלה, חברה, טכנולוגיה או סביבה", "etl/config.py"),
    "indicator.source": ("text", "worldbank or who", "worldbank או who", "etl/config.py"),
    "indicator.value_min": ("as unit", "Lower bound of the plausible range, enforced by validation", "גבול תחתון של הטווח הסביר, נאכף בבדיקות", "etl/config.py"),
    "indicator.value_max": ("as unit", "Upper bound of the plausible range, enforced by validation", "גבול עליון של הטווח הסביר, נאכף בבדיקות", "etl/config.py"),
    "indicator.updated_at": ("timestamp", "When the catalogue row was last written", "מתי רשומת הקטלוג נכתבה לאחרונה", "pipeline"),
    # world360.observation
    "observation.iso3": ("code", "Country, foreign key to world360.country", "מדינה, מפתח זר ל-world360.country", "pipeline"),
    "observation.indicator_code": ("code", "Measure, foreign key to world360.indicator", "מדד, מפתח זר ל-world360.indicator", "pipeline"),
    "observation.year": ("year", "Completed calendar year. The current year is never loaded", "שנת כספים שהסתיימה. השנה השוטפת לא נטענת", "publisher"),
    "observation.value": ("as indicator.unit", "The measured value. A missing value is a missing row, never a zero", "הערך הנמדד. ערך חסר הוא שורה חסרה, לא אפס", "World Bank WDI / WHO GHO"),
    "observation.source": ("text", "Publisher that supplied this value", "המפרסם שסיפק את הערך", "pipeline"),
    "observation.run_id": ("id", "The run that wrote the row, foreign key to world360.etl_run", "הריצה שכתבה את השורה, מפתח זר ל-world360.etl_run", "pipeline"),
    # world360.oecd_membership
    "oecd_membership.iso3": ("code", "Country, primary key and foreign key to world360.country", "מדינה, מפתח ראשי ומפתח זר ל-world360.country", "pinned list in etl/config.py"),
    "oecd_membership.country_name": ("text", "Country name at the time of pinning", "שם המדינה בזמן נעיצת הרשימה", "World Bank country endpoint"),
    "oecd_membership.is_oecd": ("text", "OECD or Non-OECD", "OECD או Non-OECD", "oecd.org member list, read 2026-12-28"),
    "oecd_membership.verified_on": ("date", "Date the member list was last checked against the official page", "התאריך שבו רשימת החברות נבדקה מול העמוד הרשמי", "manual"),
    "oecd_membership.source": ("url", "Where the member list came from", "מאיפה נלקחה רשימת החברות", "manual"),
    # bookkeeping
    "etl_run.run_id": ("id", "Run identifier, primary key", "מזהה ריצה, מפתח ראשי", "pipeline"),
    "etl_run.started_at": ("timestamp", "When the run started", "מתי הריצה החלה", "pipeline"),
    "etl_run.finished_at": ("timestamp", "When the run finished", "מתי הריצה הסתיימה", "pipeline"),
    "etl_run.status": ("text", "running, success or failed", "running, success או failed", "pipeline"),
    "etl_run.rows_loaded": ("rows", "Observations written by this run", "מספר התצפיות שנכתבו בריצה", "pipeline"),
    "etl_run.countries": ("countries", "Real countries in the dimension after the run", "מספר המדינות האמיתיות בממד אחרי הריצה", "pipeline"),
    "etl_run.indicators": ("indicators", "Indicators in the catalogue after the run", "מספר המדדים בקטלוג אחרי הריצה", "pipeline"),
    "etl_run.checks_passed": ("checks", "Validation checks that passed", "בדיקות שעברו", "pipeline"),
    "etl_run.checks_warned": ("checks", "Validation checks that warned", "בדיקות שהחזירו אזהרה", "pipeline"),
    "etl_run.checks_failed": ("checks", "Validation checks that failed", "בדיקות שנכשלו", "pipeline"),
    "etl_run.detail": ("json", "Summary line of the validation report", "שורת סיכום של דוח הבדיקות", "pipeline"),
    "data_quality_check.run_id": ("id", "Run, primary key with check_name", "ריצה, מפתח ראשי יחד עם check_name", "pipeline"),
    "data_quality_check.check_name": ("text", "Name of the check, for example fact_key_unique", "שם הבדיקה, למשל fact_key_unique", "etl/validate.py"),
    "data_quality_check.family": ("text", "structure, coverage, plausibility, freshness or reconciliation", "structure, coverage, plausibility, freshness או reconciliation", "etl/validate.py"),
    "data_quality_check.status": ("text", "pass, warn or fail", "pass, warn או fail", "etl/validate.py"),
    "data_quality_check.blocking": ("boolean", "Whether a fail stops the load", "האם כשל עוצר את הטעינה", "etl/validate.py"),
    "data_quality_check.metric": ("number", "The headline number of the check, when it has one", "המספר המרכזי של הבדיקה, כשיש כזה", "etl/validate.py"),
    "data_quality_check.detail": ("text", "One line explaining the result", "שורה שמסבירה את התוצאה", "etl/validate.py"),
    "data_quality_check.findings": ("json", "The offending rows, capped at 200", "השורות הבעייתיות, עד 200", "etl/validate.py"),
    "source_snapshot.source": ("text", "worldbank or who", "worldbank או who", "pipeline"),
    "source_snapshot.dataset": ("text", "WDI or GHO", "WDI או GHO", "pipeline"),
    "source_snapshot.indicator_code": ("code", "Indicator this snapshot belongs to", "המדד שהתמונה שייכת אליו", "pipeline"),
    "source_snapshot.fetched_at": ("timestamp", "When the publisher was read", "מתי המפרסם נקרא", "pipeline"),
    "source_snapshot.publisher_note": ("text", "The publisher's own last-updated stamp", "חתימת העדכון של המפרסם עצמו", "publisher"),
    "source_snapshot.source_url": ("url", "The exact endpoint that was called", "הכתובת המדויקת שנקראה", "pipeline"),
    "source_snapshot.row_count": ("rows", "Rows the publisher returned", "מספר השורות שהמפרסם החזיר", "pipeline"),
}

# column-name glossary for the schemas we did not build
GLOSS = {
    "release_id": ("the release (vintage) this row belongs to", "המהדורה שאליה השורה שייכת"),
    "series_id": ("the series inside the release", "הסדרה בתוך המהדורה"),
    "geography_id": ("the geography inside the release", "היחידה הגאוגרפית בתוך המהדורה"),
    "slice_id": ("the slice (dimension combination) inside the release", "החיתוך (שילוב הממדים) בתוך המהדורה"),
    "id": ("surrogate key inside the release", "מפתח פנימי בתוך המהדורה"),
    "code": ("publisher code", "קוד אצל המפרסם"),
    "name": ("name as published", "השם כפי שפורסם"),
    "unit": ("unit of measure", "יחידת מידה"),
    "topic": ("topic label", "תחום"),
    "definition": ("definition as published", "הגדרה כפי שפורסמה"),
    "frequency": ("publishing frequency", "תדירות פרסום"),
    "source_url": ("where the data came from", "מאיפה הנתונים הגיעו"),
    "metadata": ("extra publisher metadata as json", "מטא-דאטה נוספת מהמפרסם כ-json"),
    "iso3": ("ISO alpha-3 country code", "קוד מדינה תלת-אותי"),
    "iso2": ("ISO alpha-2 country code", "קוד מדינה דו-אותי"),
    "region": ("region", "אזור"),
    "income_group": ("income group", "קבוצת הכנסה"),
    "country_code": ("country code", "קוד מדינה"),
    "is_member": ("membership flag", "דגל חברות"),
    "period": ("the period the value refers to", "התקופה שאליה מתייחס הערך"),
    "value": ("the measured value", "הערך הנמדד"),
    "dataset_code": ("dataset identifier", "מזהה מערך נתונים"),
    "vintage": ("the vintage of the release", "המהדורה"),
    "fingerprint": ("hash of the source file", "טביעת אצבע של קובץ המקור"),
    "loaded_at": ("when the release was loaded", "מתי המהדורה נטענה"),
    "published_on": ("publication date", "תאריך פרסום"),
    "license": ("licence as published", "רישיון כפי שפורסם"),
    "license_url": ("licence address", "כתובת הרישיון"),
    "manifest": ("load manifest as json", "מניפסט טעינה כ-json"),
    "source_fetched_at": ("when the source was fetched", "מתי המקור נמשך"),
    "endpoint": ("the endpoint that was called", "הכתובת שנקראה"),
    "label": ("human label", "תווית קריאה"),
    "dimensions": ("dimension combination as json", "שילוב ממדים כ-json"),
    "start_month": ("first month of the stored array", "החודש הראשון של המערך"),
    "step": ("months between stored values", "חודשים בין ערכים"),
    "n_values": ("number of stored values", "מספר הערכים"),
    "vals": ("the values, stored as an array", "הערכים, שמורים כמערך"),
    "ints": ("integer values, stored as an array", "ערכים שלמים, שמורים כמערך"),
    "divisor": ("scale factor applied to the stored values", "מקדם קנה מידה לערכים"),
    "body": ("text body", "גוף הטקסט"),
    "text_id": ("text identifier", "מזהה טקסט"),
    "note_kind": ("kind of annotation", "סוג ההערה"),
    "source_series_code": ("series code at the publisher", "קוד הסדרה אצל המפרסם"),
    "source_geo_code": ("geography code at the publisher", "קוד היחידה הגאוגרפית אצל המפרסם"),
    "period_year": ("year the annotation refers to", "השנה שההערה מתייחסת אליה"),
    "country_name": ("country name", "שם המדינה"),
    "company_name": ("company name", "שם החברה"),
    "source_entity_code": ("entity code at the publisher", "קוד הישות אצל המפרסם"),
    "reported_on": ("date the figure was reported", "התאריך שבו הדוח פורסם"),
    "currency": ("currency of the value", "מטבע הערך"),
    "source_rank": ("rank at the publisher", "דירוג אצל המפרסם"),
    "statement_url": ("link to the source statement", "קישור לדוח המקור"),
    "facts_bigits": ("number of stored fact values", "מספר ערכי העובדה"),
    "fact_blocks": ("number of fact blocks", "מספר בלוקי עובדות"),
    "series_count": ("series in the release", "סדרות במהדורה"),
    "geo_count": ("geographies in the release", "יחידות גאוגרפיות במהדורה"),
    "slice_count": ("slices in the release", "חיתוכים במהדורה"),
    "min_period": ("earliest period", "התקופה המוקדמת"),
    "max_period": ("latest period", "התקופה המאוחרת"),
    "status": ("status", "סטטוס"),
    "reason": ("why the gap exists", "הסיבה לפער"),
    "next_requirement": ("what is needed next", "מה נדרש בהמשך"),
    "checked_on": ("when the gap was checked", "מתי הפער נבדק"),
    "requested_measure": ("the measure that was asked for", "המדד שהתבקש"),
    "is_euro_area_member": ("euro area membership flag", "דגל חברות בגוש האירו"),
    "observed_on": ("date observed", "תאריך התצפית"),
    "source_release_id": ("release the row came from", "המהדורה שממנה הגיעה השורה"),
    "m49": ("UN M49 code", "קוד M49 של האו\"ם"),
    "un_region": ("UN region", "אזור לפי האו\"ם"),
    "un_subregion": ("UN subregion", "תת-אזור לפי האו\"ם"),
    "un_intermediate_subregion": ("UN intermediate region", "אזור ביניים לפי האו\"ם"),
    "release_date": ("release date", "תאריך פרסום"),
    "edition_date": ("edition of the forecast", "מהדורת התחזית"),
    "dataset": ("dataset", "מערך נתונים"),
    "year": ("calendar year", "שנה קלנדרית"),
    "provider": ("data provider", "ספק הנתונים"),
    "access_url": ("access address", "כתובת גישה"),
    "methodology": ("methodology note", "הערת מתודולוגיה"),
    "notes": ("free-text notes", "הערות חופשיות"),
    "category": ("category", "קטגוריה"),
    "measure_kind": ("kind of measure", "סוג המדד"),
}


# Measures and derived columns that appear in the serving views. Keyed by
# column name, used when there is no table-qualified entry above.
MEASURES = {
    "country": ("text", "country name", "שם המדינה", "world360.country"),
    "country_name": ("text", "country name", "שם המדינה", "world360.country"),
    "region": ("text", "World Bank region", "אזור לפי הבנק העולמי", "world360.country"),
    "income_level": ("text", "income group", "קבוצת הכנסה", "world360.country"),
    "income_group": ("text", "income group, legacy column name", "קבוצת הכנסה, שם עמודה מהגרסה הקודמת", "world360.country"),
    "geo_type": ("text", "Country or Aggregate, legacy column", "Country או Aggregate, עמודה מהגרסה הקודמת", "derived"),
    "year": ("year", "calendar year", "שנה קלנדרית", "publisher"),
    "gdp_bn": ("US$ billions", "GDP, current prices", 'תמ"ג במחירים שוטפים', "NY.GDP.MKTP.CD / 1e9"),
    "gdp_pc": ("US$ per person", "GDP per capita, current prices", 'תמ"ג לנפש במחירים שוטפים', "NY.GDP.PCAP.CD"),
    "gdp_growth": ("% per year", "GDP growth, annual", 'צמיחת תמ"ג שנתית', "NY.GDP.MKTP.KD.ZG"),
    "gdp_pc_growth": ("% per year", "GDP per capita growth against the previous year", 'צמיחת תמ"ג לנפש מול השנה הקודמת', "derived from gdp_pc"),
    "gdp_5y_change_pct": ("% over 5 years", "GDP change against the same country five years earlier", 'שינוי בתמ"ג מול אותה מדינה חמש שנים קודם', "derived from gdp_bn"),
    "gdp_rank_world": ("rank", "Rank by GDP within the year, 1 is largest", 'דירוג לפי תמ"ג בתוך השנה, 1 הוא הגדול', "derived, window over year"),
    "gdp_pc_rank_world": ("rank", "Rank by GDP per capita within the year, 1 is highest", 'דירוג לפי תמ"ג לנפש בתוך השנה, 1 הוא הגבוה', "derived, window over year"),
    "inflation": ("% per year", "Inflation, consumer prices", "אינפלציה, מחירי צרכן", "FP.CPI.TOTL.ZG"),
    "unemployment": ("% of labour force", "Unemployment, total", "אבטלה, סה\"כ", "SL.UEM.TOTL.ZS"),
    "population": ("people", "Population, total", 'אוכלוסייה, סה"כ', "SP.POP.TOTL"),
    "population_growth": ("% per year", "Population growth, annual", "גידול אוכלוסייה שנתי", "SP.POP.GROW"),
    "life_exp": ("years", "Life expectancy at birth, total", "תוחלת חיים בלידה", "SP.DYN.LE00.IN"),
    "fertility": ("births per woman", "Fertility rate", "שיעור פריון", "SP.DYN.TFRT.IN"),
    "urban_pct": ("%", "Urban population share", "שיעור האוכלוסייה העירונית", "SP.URB.TOTL.IN.ZS"),
    "pop65_pct": ("%", "Population aged 65 and over", "בני 65 ומעלה", "SP.POP.65UP.TO.ZS"),
    "under5_mortality": ("per 1,000 births", "Under-5 mortality", "תמותת ילדים עד גיל 5", "SH.DYN.MORT"),
    "health_spend_pct_gdp": ("% of GDP", "Current health expenditure", 'הוצאה לאומית לבריאות', "SH.XPD.CHEX.GD.ZS"),
    "edu_spend_pct_gdp": ("% of GDP", "Government expenditure on education", "הוצאה ממשלתית לחינוך", "SE.XPD.TOTL.GD.ZS"),
    "internet_pct": ("%", "Individuals using the Internet", "משתמשי אינטרנט", "IT.NET.USER.ZS"),
    "mobile_per100": ("per 100 people", "Mobile cellular subscriptions", "מנויי סלולר", "IT.CEL.SETS.P2"),
    "electricity_pct": ("%", "Access to electricity", "גישה לחשמל", "EG.ELC.ACCS.ZS"),
    "energy_pc": ("kg of oil equivalent", "Energy use per capita", 'צריכת אנרגיה לנפש', "EG.USE.PCAP.KG.OE"),
    "forest_pct": ("% of land", "Forest area", "שטח יער", "AG.LND.FRST.ZS"),
    "co2_pc": ("t CO2e", "CO2 emissions per capita", "פליטת CO2 לנפש", "EN.GHG.CO2.PC.CE.AR5"),
    "trade_pct_gdp": ("% of GDP", "Trade, exports plus imports", 'סחר חוץ', "NE.TRD.GNFS.ZS"),
    "fdi_pct_gdp": ("% of GDP", "Foreign direct investment, net inflows", "השקעות זרות ישירות נטו", "BX.KLT.DINV.WD.GD.ZS"),
    "measures_present": ("count", "How many of the 24 measures this row carries", "כמה מתוך 24 המדדים יש בשורה", "derived"),
    "weo_growth": ("% per year", "IMF WEO real GDP growth. Empty in world360: not collected yet", "צמיחת תמ\"ג של קרן המטבע. ריק ב-world360: עוד לא נאסף", "IMF WEO, not in this pipeline"),
    "gov_debt": ("% of GDP", "General government debt. Empty in world360: not collected yet", "חוב ממשלתי. ריק ב-world360: עוד לא נאסף", "IMF WEO, not in this pipeline"),
    "hpi_real": ("index", "Real house price index. Empty in world360: not collected yet", "מדד מחירי דיור ריאלי. ריק ב-world360: עוד לא נאסף", "BIS, not in this pipeline"),
    "hdi": ("index 0-1", "Human Development Index. Empty in world360: not collected yet", "מדד התפתחות אנושית. ריק ב-world360: עוד לא נאסף", "UNDP, not in this pipeline"),
    "countries": ("count", "Number of countries in the group", "מספר המדינות בקבוצה", "derived"),
    "countries_reporting": ("count", "Countries reporting this indicator in this year", "מדינות שמדווחות על המדד בשנה זו", "derived"),
    "avg_measures": ("count", "Average number of measures per country in the year", "מספר מדדים ממוצע למדינה בשנה", "derived"),
    "min_measures": ("count", "Fewest measures any country has in the year", "המספר הנמוך ביותר של מדדים למדינה בשנה", "derived"),
    "max_measures": ("count", "Most measures any country has in the year", "המספר הגבוה ביותר של מדדים למדינה בשנה", "derived"),
    "check_name": ("text", "Name of the validation check", "שם בדיקת האיכות", "etl/validate.py"),
    "family": ("text", "Check family", "משפחת הבדיקה", "etl/validate.py"),
    "status": ("text", "pass, warn or fail", "pass, warn או fail", "etl/validate.py"),
    "blocking": ("boolean", "Whether a fail stops the load", "האם כשל עוצר את הטעינה", "etl/validate.py"),
    "metric": ("number", "Headline number of the check", "המספר המרכזי של הבדיקה", "etl/validate.py"),
    "detail": ("text", "One line explaining the result", "שורה שמסבירה את התוצאה", "etl/validate.py"),
    "duration_seconds": ("seconds", "How long the run took", "משך הריצה בשניות", "derived"),
    "rows_loaded": ("rows", "Observations written by the run", "תצפיות שנכתבו בריצה", "derived"),
    "checks_passed": ("checks", "Checks that passed", "בדיקות שעברו", "derived"),
    "checks_warned": ("checks", "Checks that warned", "בדיקות שהזהירו", "derived"),
    "checks_failed": ("checks", "Checks that failed", "בדיקות שנכשלו", "derived"),
    "indicators": ("count", "Indicators in the catalogue", "מדדים בקטלוג", "derived"),
    "name_en": ("text", "Indicator name in English", "שם המדד באנגלית", "etl/config.py"),
    "run_id": ("id", "Run that produced the row", "הריצה שהפיקה את השורה", "world360.etl_run"),
    "started_at": ("timestamp", "When the run started", "מתי הריצה החלה", "world360.etl_run"),
    "finished_at": ("timestamp", "When the run finished", "מתי הריצה הסתיימה", "world360.etl_run"),
    "iso3": ("code", "ISO alpha-3 country code", "קוד מדינה תלת-אותי", "world360.country"),
    "topic": ("text", "Topic label", "תחום", "world360.indicator"),
}

UNIT_BY_SUFFIX = [
    ("_pct_gdp", "% of GDP"), ("_pct", "%"), ("_bn", "US$ billions"), ("_pc", "per person"),
    ("_rank", "rank"), ("_year", "year"), ("_count", "count"), ("_id", "identifier"),
]


def unit_guess(column: str) -> str:
    for suffix, unit in UNIT_BY_SUFFIX:
        if column.endswith(suffix):
            return unit
    return ""


def main() -> int:
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("DATABASE_URL is not set", file=sys.stderr)
        return 1
    dsn = dsn.replace("&channel_binding=require", "").replace("?channel_binding=require&", "?")
    conn = psycopg2.connect(dsn, connect_timeout=30)
    cur = conn.cursor()

    cur.execute(
        """
        select c.table_schema, c.table_name, t.table_type, c.column_name, c.data_type, c.is_nullable
        from information_schema.columns c
        join information_schema.tables t
          on t.table_schema = c.table_schema and t.table_name = c.table_name
        where c.table_schema = any(%s)
        order by c.table_schema, c.table_name, c.ordinal_position
        """, (SCHEMAS,))
    rows = cur.fetchall()

    cur.execute(
        """
        select n.nspname, cl.relname, a.attname
        from pg_constraint con
        join pg_class cl on cl.oid = con.conrelid
        join pg_namespace n on n.oid = cl.relnamespace
        join unnest(con.conkey) k(attnum) on true
        join pg_attribute a on a.attrelid = con.conrelid and a.attnum = k.attnum
        where con.contype = 'p' and n.nspname = any(%s)
        group by 1, 2, 3
        """, (SCHEMAS,))
    pk = {(s, t, c) for s, t, c in cur.fetchall()}

    cur.execute(
        """
        select ns.nspname, cl.relname, array_agg(a.attname), rns.nspname, rcl.relname
        from pg_constraint con
        join pg_class cl on cl.oid = con.conrelid
        join pg_namespace ns on ns.oid = cl.relnamespace
        join pg_class rcl on rcl.oid = con.confrelid
        join pg_namespace rns on rns.oid = rcl.relnamespace
        join unnest(con.conkey) k(attnum) on true
        join pg_attribute a on a.attrelid = con.conrelid and a.attnum = k.attnum
        where con.contype = 'f' and ns.nspname = any(%s)
        group by 1, 2, 4, 5
        """, (SCHEMAS,))
    fk = {}
    for s, t, cols, rs, rt in cur.fetchall():
        for c in cols:
            fk[(s, t, c)] = f"{rs}.{rt}"

    cur.execute(
        """
        select t.table_schema, t.table_name, t.table_type,
               pg_total_relation_size(quote_ident(t.table_schema) || '.' || quote_ident(t.table_name)) as bytes,
               (select reltuples::bigint from pg_class c join pg_namespace n on n.oid = c.relnamespace
                 where n.nspname = t.table_schema and c.relname = t.table_name) as est_rows
        from information_schema.tables t
        where t.table_schema = any(%s)
        order by t.table_schema, t.table_name
        """, (SCHEMAS,))
    meta = {(s, t): (tt, b, r) for s, t, tt, b, r in cur.fetchall()}

    view_counts = {}
    for (ts, tn), (tt, b, est) in list(meta.items()):
        if tt == "VIEW":
            try:
                cur.execute(f'select count(*) from "{ts}"."{tn}"')
                view_counts[(ts, tn)] = cur.fetchone()[0]
            except Exception:  # noqa: BLE001 - a view we cannot count simply has no number
                conn.rollback()

    by_table = defaultdict(list)
    for s, t, tt, col, dtype, nullable in rows:
        by_table[(s, t)].append((col, dtype, nullable))

    out = []
    out.append("# Data dictionary\n")
    out.append("Every schema, table, view and column on the World360 Neon branch: type, unit, meaning in English and Hebrew, source and keys.\n")
    out.append("Generated from the live catalog by `tools/build_data_dictionary.py` on 2026-12-28. Structure comes from the database, so it cannot drift from reality. Meaning and unit are hand-written for `world360` and glossed from column names for the older schemas.\n")
    out.append("**Keys:** `PK` primary key, `FK` foreign key with its parent named. **Null = yes** means the column can be empty, and for a measure that always means *not published*, never zero.\n")
    out.append("## Schemas at a glance\n")
    out.append("| Schema | What it is |")
    out.append("| --- | --- |")
    for s in SCHEMAS:
        out.append(f"| `{s}` | {SCHEMA_NOTES[s]} |")
    out.append("")

    for s in SCHEMAS:
        out.append(f"## Schema `{s}`\n")
        out.append(SCHEMA_NOTES[s] + "\n")
        for (ts, tn) in sorted(k for k in by_table if k[0] == s):
            tt, b, est = meta.get((ts, tn), ("BASE TABLE", 0, None))
            kind = "view" if tt == "VIEW" else "table"
            out.append(f"### `{ts}.{tn}` ({kind})\n")
            if kind == "view":
                rows_n = view_counts.get((ts, tn))
                out.append(f"Rows: {rows_n if rows_n is not None else 'not counted'}. A view holds no data of its own; size is the tables underneath.\n")
            else:
                out.append(f"Rows: {est if est and est > 0 else 'not analysed'}. Size on disk: {b / 1024:.0f} kB.\n")
            out.append("| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |")
            out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
            for col, dtype, nullable in by_table[(ts, tn)]:
                spec = SPEC.get(f"{tn}.{col}") or MEASURES.get(col)
                if spec:
                    unit, en, he, source = spec
                else:
                    en, he = GLOSS.get(col, ("", ""))
                    unit = unit_guess(col)
                    source = ""
                keys = []
                if (ts, tn, col) in pk:
                    keys.append("PK")
                if (ts, tn, col) in fk:
                    keys.append(f"FK to `{fk[(ts, tn, col)]}`")
                clean_type = (dtype.replace("character varying", "varchar")
                                   .replace("double precision", "float8")
                                   .replace("timestamp with time zone", "timestamptz")
                                   .replace("smallint", "int2").replace("integer", "int4")
                                   .replace("character", "char").replace("ARRAY", "array"))
                out.append("| `{}` | {} | {} | {} | {} | {} | {} | {} |".format(
                    col, clean_type, "yes" if nullable == "YES" else "no",
                    ", ".join(keys), unit, en, he, source))
            out.append("")
    out.append("## Regenerate\n")
    out.append("```bash\nexport DATABASE_URL='postgresql://...'\npython tools/build_data_dictionary.py\n```\n")

    with open("docs/data-dictionary.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print(f"wrote docs/data-dictionary.md: {len(rows)} columns across {len(by_table)} relations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
