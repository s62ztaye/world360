# Data dictionary

Every schema, table, view and column on the World360 Neon branch: type, unit, meaning in English and Hebrew, source and keys.

Generated from the live catalog by `tools/build_data_dictionary.py` on 2026-12-28. Structure comes from the database, so it cannot drift from reality. Meaning and unit are hand-written for `world360` and glossed from column names for the older schemas.

**Keys:** `PK` primary key, `FK` foreign key with its parent named. **Null = yes** means the column can be empty, and for a measure that always means *not published*, never zero.

## Schemas at a glance

| Schema | What it is |
| --- | --- |
| `world360` | Owned by the pipeline, written by etl/load.py in one transaction per run. Everything a consumer should read lives here. |
| `public` | Dashboard surface. `world360_panel` is the legacy view kept so an existing report does not break; two demo tables are left over from the Neon starter project. |
| `warehouse` | Multi-source release warehouse built by earlier work: one array-packed fact table per release, exploded by the `fact` view into 63.8M values across 18 datasets. |
| `atlas` | A parallel fact model built by earlier work. Not read by the pipeline or the dashboard. |
| `world_bank` | A small earlier World Bank only build. Superseded by `world360`, kept for reference. |

## Schema `world360`

Owned by the pipeline, written by etl/load.py in one transaction per run. Everything a consumer should read lives here.

### `world360.country` (table)

Rows: 296. Size on disk: 192 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | no | PK | code | ISO 3166-1 alpha-3 country code, as the publisher writes it | קוד מדינה תלת-אותי לפי ISO 3166-1, כפי שהמפרסם כותב אותו | World Bank country endpoint |
| `iso2` | text | yes |  | code | ISO 3166-1 alpha-2 code | קוד מדינה דו-אותי | World Bank country endpoint |
| `country_name` | text | no |  | text | Country name in English | שם המדינה באנגלית | World Bank country endpoint |
| `region` | text | yes |  | text | World Bank region, empty for aggregates | אזור לפי הבנק העולמי, ריק עבור אגרגטים | World Bank country endpoint |
| `income_level` | text | yes |  | text | Low, lower middle, upper middle or high income | רמת הכנסה: נמוכה, בינונית-נמוכה, בינונית-גבוהה, גבוהה | World Bank country endpoint |
| `lending_type` | text | yes |  | text | IDA, IBRD, blend or not classified | סוג הלוואה: IDA, IBRD, משולב או לא מסווג | World Bank country endpoint |
| `capital` | text | yes |  | text | Capital city | עיר הבירה | World Bank country endpoint |
| `latitude` | float8 | yes |  | degrees | Latitude of the capital, for maps | קו רוחב של הבירה, לשימוש במפות | World Bank country endpoint |
| `longitude` | float8 | yes |  | degrees | Longitude of the capital, for maps | קו אורך של הבירה, לשימוש במפות | World Bank country endpoint |
| `is_aggregate` | boolean | no |  | boolean | True for regional and income groups, false for countries | אמת עבור אזורים וקבוצות הכנסה, שקר עבור מדינות | derived at ingest |
| `updated_at` | timestamptz | no |  | timestamp | When the row was last refreshed | מתי השורה עודכנה לאחרונה | pipeline |

### `world360.data_quality_check` (table)

Rows: 62. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `run_id` | bigint | no | PK, FK to `world360.etl_run` | id | Run, primary key with check_name | ריצה, מפתח ראשי יחד עם check_name | pipeline |
| `check_name` | text | no | PK | text | Name of the check, for example fact_key_unique | שם הבדיקה, למשל fact_key_unique | etl/validate.py |
| `family` | text | no |  | text | structure, coverage, plausibility, freshness or reconciliation | structure, coverage, plausibility, freshness או reconciliation | etl/validate.py |
| `status` | text | no |  | text | pass, warn or fail | pass, warn או fail | etl/validate.py |
| `blocking` | boolean | no |  | boolean | Whether a fail stops the load | האם כשל עוצר את הטעינה | etl/validate.py |
| `metric` | float8 | yes |  | number | The headline number of the check, when it has one | המספר המרכזי של הבדיקה, כשיש כזה | etl/validate.py |
| `detail` | text | yes |  | text | One line explaining the result | שורה שמסבירה את התוצאה | etl/validate.py |
| `findings` | jsonb | yes |  | json | The offending rows, capped at 200 | השורות הבעייתיות, עד 200 | etl/validate.py |

### `world360.etl_run` (table)

Rows: not analysed. Size on disk: 32 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `run_id` | bigint | no | PK | id | Run identifier, primary key | מזהה ריצה, מפתח ראשי | pipeline |
| `started_at` | timestamptz | no |  | timestamp | When the run started | מתי הריצה החלה | pipeline |
| `finished_at` | timestamptz | yes |  | timestamp | When the run finished | מתי הריצה הסתיימה | pipeline |
| `status` | text | no |  | text | running, success or failed | running, success או failed | pipeline |
| `rows_loaded` | int4 | yes |  | rows | Observations written by this run | מספר התצפיות שנכתבו בריצה | pipeline |
| `countries` | int4 | yes |  | countries | Real countries in the dimension after the run | מספר המדינות האמיתיות בממד אחרי הריצה | pipeline |
| `indicators` | int4 | yes |  | indicators | Indicators in the catalogue after the run | מספר המדדים בקטלוג אחרי הריצה | pipeline |
| `checks_passed` | int4 | yes |  | checks | Validation checks that passed | בדיקות שעברו | pipeline |
| `checks_warned` | int4 | yes |  | checks | Validation checks that warned | בדיקות שהחזירו אזהרה | pipeline |
| `checks_failed` | int4 | yes |  | checks | Validation checks that failed | בדיקות שנכשלו | pipeline |
| `detail` | jsonb | yes |  | json | Summary line of the validation report | שורת סיכום של דוח הבדיקות | pipeline |

### `world360.indicator` (table)

Rows: 24. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK | code | Publisher indicator code, for example NY.GDP.MKTP.CD | קוד המדד אצל המפרסם, למשל NY.GDP.MKTP.CD | etl/config.py |
| `name_en` | text | no |  | text | Indicator name in English | שם המדד באנגלית | etl/config.py |
| `name_he` | text | yes |  | text | Indicator name in Hebrew | שם המדד בעברית | etl/config.py |
| `unit` | text | yes |  | text | Unit of the value: US$, %, years, people, t CO2e and so on | יחידת הערך: דולר, אחוז, שנים, נפשות, טון CO2 ועוד | etl/config.py |
| `topic` | text | yes |  | text | Economy, Society, Technology or Environment | כלכלה, חברה, טכנולוגיה או סביבה | etl/config.py |
| `source` | text | no |  | text | worldbank or who | worldbank או who | etl/config.py |
| `value_min` | float8 | yes |  | as unit | Lower bound of the plausible range, enforced by validation | גבול תחתון של הטווח הסביר, נאכף בבדיקות | etl/config.py |
| `value_max` | float8 | yes |  | as unit | Upper bound of the plausible range, enforced by validation | גבול עליון של הטווח הסביר, נאכף בבדיקות | etl/config.py |
| `updated_at` | timestamptz | no |  | timestamp | When the catalogue row was last written | מתי רשומת הקטלוג נכתבה לאחרונה | pipeline |

### `world360.observation` (table)

Rows: 158504. Size on disk: 23328 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | no | PK, FK to `world360.country` | code | Country, foreign key to world360.country | מדינה, מפתח זר ל-world360.country | pipeline |
| `indicator_code` | text | no | PK, FK to `world360.indicator` | code | Measure, foreign key to world360.indicator | מדד, מפתח זר ל-world360.indicator | pipeline |
| `year` | int2 | no | PK | year | Completed calendar year. The current year is never loaded | שנת כספים שהסתיימה. השנה השוטפת לא נטענת | publisher |
| `value` | float8 | no |  | as indicator.unit | The measured value. A missing value is a missing row, never a zero | הערך הנמדד. ערך חסר הוא שורה חסרה, לא אפס | World Bank WDI / WHO GHO |
| `source` | text | no |  | text | Publisher that supplied this value | המפרסם שסיפק את הערך | pipeline |
| `run_id` | bigint | yes | FK to `world360.etl_run` | id | The run that wrote the row, foreign key to world360.etl_run | הריצה שכתבה את השורה, מפתח זר ל-world360.etl_run | pipeline |

### `world360.oecd_membership` (table)

Rows: 296. Size on disk: 152 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | no | PK, FK to `world360.country` | code | Country, primary key and foreign key to world360.country | מדינה, מפתח ראשי ומפתח זר ל-world360.country | pinned list in etl/config.py |
| `country_name` | text | yes |  | text | Country name at the time of pinning | שם המדינה בזמן נעיצת הרשימה | World Bank country endpoint |
| `is_oecd` | text | no |  | text | OECD or Non-OECD | OECD או Non-OECD | oecd.org member list, read 2026-12-28 |
| `verified_on` | date | no |  | date | Date the member list was last checked against the official page | התאריך שבו רשימת החברות נבדקה מול העמוד הרשמי | manual |
| `source` | text | no |  | url | Where the member list came from | מאיפה נלקחה רשימת החברות | manual |

### `world360.source_snapshot` (table)

Rows: 72. Size on disk: 72 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `source` | text | no | PK | text | worldbank or who | worldbank או who | pipeline |
| `dataset` | text | no | PK | text | WDI or GHO | WDI או GHO | pipeline |
| `indicator_code` | text | no | PK | code | Indicator this snapshot belongs to | המדד שהתמונה שייכת אליו | pipeline |
| `fetched_at` | timestamptz | no | PK | timestamp | When the publisher was read | מתי המפרסם נקרא | pipeline |
| `publisher_note` | text | yes |  | text | The publisher's own last-updated stamp | חתימת העדכון של המפרסם עצמו | publisher |
| `source_url` | text | yes |  | url | The exact endpoint that was called | הכתובת המדויקת שנקראה | pipeline |
| `row_count` | int4 | yes |  | rows | Rows the publisher returned | מספר השורות שהמפרסם החזיר | pipeline |

### `world360.v_country_base` (view)

Rows: 7812. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `country_name` | text | yes |  | text | country name | שם המדינה | world360.country |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_level` | text | yes |  | text | income group | קבוצת הכנסה | world360.country |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `gdp_pc` | float8 | yes |  | US$ per person | GDP per capita, current prices | תמ"ג לנפש במחירים שוטפים | NY.GDP.PCAP.CD |
| `gdp_growth` | float8 | yes |  | % per year | GDP growth, annual | צמיחת תמ"ג שנתית | NY.GDP.MKTP.KD.ZG |
| `inflation` | float8 | yes |  | % per year | Inflation, consumer prices | אינפלציה, מחירי צרכן | FP.CPI.TOTL.ZG |
| `unemployment` | float8 | yes |  | % of labour force | Unemployment, total | אבטלה, סה"כ | SL.UEM.TOTL.ZS |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `population_growth` | float8 | yes |  | % per year | Population growth, annual | גידול אוכלוסייה שנתי | SP.POP.GROW |
| `life_exp` | float8 | yes |  | years | Life expectancy at birth, total | תוחלת חיים בלידה | SP.DYN.LE00.IN |
| `fertility` | float8 | yes |  | births per woman | Fertility rate | שיעור פריון | SP.DYN.TFRT.IN |
| `urban_pct` | float8 | yes |  | % | Urban population share | שיעור האוכלוסייה העירונית | SP.URB.TOTL.IN.ZS |
| `pop65_pct` | float8 | yes |  | % | Population aged 65 and over | בני 65 ומעלה | SP.POP.65UP.TO.ZS |
| `under5_mortality` | float8 | yes |  | per 1,000 births | Under-5 mortality | תמותת ילדים עד גיל 5 | SH.DYN.MORT |
| `health_spend_pct_gdp` | float8 | yes |  | % of GDP | Current health expenditure | הוצאה לאומית לבריאות | SH.XPD.CHEX.GD.ZS |
| `edu_spend_pct_gdp` | float8 | yes |  | % of GDP | Government expenditure on education | הוצאה ממשלתית לחינוך | SE.XPD.TOTL.GD.ZS |
| `internet_pct` | float8 | yes |  | % | Individuals using the Internet | משתמשי אינטרנט | IT.NET.USER.ZS |
| `mobile_per100` | float8 | yes |  | per 100 people | Mobile cellular subscriptions | מנויי סלולר | IT.CEL.SETS.P2 |
| `electricity_pct` | float8 | yes |  | % | Access to electricity | גישה לחשמל | EG.ELC.ACCS.ZS |
| `energy_pc` | float8 | yes |  | kg of oil equivalent | Energy use per capita | צריכת אנרגיה לנפש | EG.USE.PCAP.KG.OE |
| `forest_pct` | float8 | yes |  | % of land | Forest area | שטח יער | AG.LND.FRST.ZS |
| `co2_pc` | float8 | yes |  | t CO2e | CO2 emissions per capita | פליטת CO2 לנפש | EN.GHG.CO2.PC.CE.AR5 |
| `trade_pct_gdp` | float8 | yes |  | % of GDP | Trade, exports plus imports | סחר חוץ | NE.TRD.GNFS.ZS |
| `fdi_pct_gdp` | float8 | yes |  | % of GDP | Foreign direct investment, net inflows | השקעות זרות ישירות נטו | BX.KLT.DINV.WD.GD.ZS |
| `measures_present` | bigint | yes |  | count | How many of the 24 measures this row carries | כמה מתוך 24 המדדים יש בשורה | derived |

### `world360.v_country_year` (view)

Rows: 7812. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `country_name` | text | yes |  | text | country name | שם המדינה | world360.country |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_level` | text | yes |  | text | income group | קבוצת הכנסה | world360.country |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `gdp_pc` | float8 | yes |  | US$ per person | GDP per capita, current prices | תמ"ג לנפש במחירים שוטפים | NY.GDP.PCAP.CD |
| `gdp_growth` | float8 | yes |  | % per year | GDP growth, annual | צמיחת תמ"ג שנתית | NY.GDP.MKTP.KD.ZG |
| `inflation` | float8 | yes |  | % per year | Inflation, consumer prices | אינפלציה, מחירי צרכן | FP.CPI.TOTL.ZG |
| `unemployment` | float8 | yes |  | % of labour force | Unemployment, total | אבטלה, סה"כ | SL.UEM.TOTL.ZS |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `population_growth` | float8 | yes |  | % per year | Population growth, annual | גידול אוכלוסייה שנתי | SP.POP.GROW |
| `life_exp` | float8 | yes |  | years | Life expectancy at birth, total | תוחלת חיים בלידה | SP.DYN.LE00.IN |
| `fertility` | float8 | yes |  | births per woman | Fertility rate | שיעור פריון | SP.DYN.TFRT.IN |
| `urban_pct` | float8 | yes |  | % | Urban population share | שיעור האוכלוסייה העירונית | SP.URB.TOTL.IN.ZS |
| `pop65_pct` | float8 | yes |  | % | Population aged 65 and over | בני 65 ומעלה | SP.POP.65UP.TO.ZS |
| `under5_mortality` | float8 | yes |  | per 1,000 births | Under-5 mortality | תמותת ילדים עד גיל 5 | SH.DYN.MORT |
| `health_spend_pct_gdp` | float8 | yes |  | % of GDP | Current health expenditure | הוצאה לאומית לבריאות | SH.XPD.CHEX.GD.ZS |
| `edu_spend_pct_gdp` | float8 | yes |  | % of GDP | Government expenditure on education | הוצאה ממשלתית לחינוך | SE.XPD.TOTL.GD.ZS |
| `internet_pct` | float8 | yes |  | % | Individuals using the Internet | משתמשי אינטרנט | IT.NET.USER.ZS |
| `mobile_per100` | float8 | yes |  | per 100 people | Mobile cellular subscriptions | מנויי סלולר | IT.CEL.SETS.P2 |
| `electricity_pct` | float8 | yes |  | % | Access to electricity | גישה לחשמל | EG.ELC.ACCS.ZS |
| `energy_pc` | float8 | yes |  | kg of oil equivalent | Energy use per capita | צריכת אנרגיה לנפש | EG.USE.PCAP.KG.OE |
| `forest_pct` | float8 | yes |  | % of land | Forest area | שטח יער | AG.LND.FRST.ZS |
| `co2_pc` | float8 | yes |  | t CO2e | CO2 emissions per capita | פליטת CO2 לנפש | EN.GHG.CO2.PC.CE.AR5 |
| `trade_pct_gdp` | float8 | yes |  | % of GDP | Trade, exports plus imports | סחר חוץ | NE.TRD.GNFS.ZS |
| `fdi_pct_gdp` | float8 | yes |  | % of GDP | Foreign direct investment, net inflows | השקעות זרות ישירות נטו | BX.KLT.DINV.WD.GD.ZS |
| `measures_present` | bigint | yes |  | count | How many of the 24 measures this row carries | כמה מתוך 24 המדדים יש בשורה | derived |
| `is_oecd` | text | yes |  |  |  |  |  |
| `gdp_pc_growth` | float8 | yes |  | % per year | GDP per capita growth against the previous year | צמיחת תמ"ג לנפש מול השנה הקודמת | derived from gdp_pc |
| `gdp_5y_change_pct` | float8 | yes |  | % over 5 years | GDP change against the same country five years earlier | שינוי בתמ"ג מול אותה מדינה חמש שנים קודם | derived from gdp_bn |
| `gdp_rank_world` | bigint | yes |  | rank | Rank by GDP within the year, 1 is largest | דירוג לפי תמ"ג בתוך השנה, 1 הוא הגדול | derived, window over year |
| `gdp_pc_rank_world` | bigint | yes |  | rank | Rank by GDP per capita within the year, 1 is highest | דירוג לפי תמ"ג לנפש בתוך השנה, 1 הוא הגבוה | derived, window over year |

### `world360.v_coverage` (view)

Rows: 821. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `indicator_code` | text | yes |  |  |  |  |  |
| `name_en` | text | yes |  | text | Indicator name in English | שם המדד באנגלית | etl/config.py |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `countries_reporting` | bigint | yes |  | count | Countries reporting this indicator in this year | מדינות שמדווחות על המדד בשנה זו | derived |

### `world360.v_data_quality` (view)

Rows: 13. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `run_id` | bigint | yes |  | id | Run that produced the row | הריצה שהפיקה את השורה | world360.etl_run |
| `finished_at` | timestamptz | yes |  | timestamp | When the run finished | מתי הריצה הסתיימה | world360.etl_run |
| `check_name` | text | yes |  | text | Name of the validation check | שם בדיקת האיכות | etl/validate.py |
| `family` | text | yes |  | text | Check family | משפחת הבדיקה | etl/validate.py |
| `status` | text | yes |  | text | pass, warn or fail | pass, warn או fail | etl/validate.py |
| `blocking` | boolean | yes |  | boolean | Whether a fail stops the load | האם כשל עוצר את הטעינה | etl/validate.py |
| `metric` | float8 | yes |  | number | Headline number of the check | המספר המרכזי של הבדיקה | etl/validate.py |
| `detail` | text | yes |  | text | One line explaining the result | שורה שמסבירה את התוצאה | etl/validate.py |

### `world360.v_etl_runs` (view)

Rows: 5. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `run_id` | bigint | yes |  | id | Run that produced the row | הריצה שהפיקה את השורה | world360.etl_run |
| `started_at` | timestamptz | yes |  | timestamp | When the run started | מתי הריצה החלה | world360.etl_run |
| `finished_at` | timestamptz | yes |  | timestamp | When the run finished | מתי הריצה הסתיימה | world360.etl_run |
| `duration_seconds` | int4 | yes |  | seconds | How long the run took | משך הריצה בשניות | derived |
| `status` | text | yes |  | text | pass, warn or fail | pass, warn או fail | etl/validate.py |
| `rows_loaded` | int4 | yes |  | rows | Observations written by the run | תצפיות שנכתבו בריצה | derived |
| `countries` | int4 | yes |  | count | Number of countries in the group | מספר המדינות בקבוצה | derived |
| `indicators` | int4 | yes |  | count | Indicators in the catalogue | מדדים בקטלוג | derived |
| `checks_passed` | int4 | yes |  | checks | Checks that passed | בדיקות שעברו | derived |
| `checks_warned` | int4 | yes |  | checks | Checks that warned | בדיקות שהזהירו | derived |
| `checks_failed` | int4 | yes |  | checks | Checks that failed | בדיקות שנכשלו | derived |

### `world360.v_latest` (view)

Rows: 217. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `country_name` | text | yes |  | text | country name | שם המדינה | world360.country |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_level` | text | yes |  | text | income group | קבוצת הכנסה | world360.country |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `gdp_pc` | float8 | yes |  | US$ per person | GDP per capita, current prices | תמ"ג לנפש במחירים שוטפים | NY.GDP.PCAP.CD |
| `gdp_growth` | float8 | yes |  | % per year | GDP growth, annual | צמיחת תמ"ג שנתית | NY.GDP.MKTP.KD.ZG |
| `inflation` | float8 | yes |  | % per year | Inflation, consumer prices | אינפלציה, מחירי צרכן | FP.CPI.TOTL.ZG |
| `unemployment` | float8 | yes |  | % of labour force | Unemployment, total | אבטלה, סה"כ | SL.UEM.TOTL.ZS |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `population_growth` | float8 | yes |  | % per year | Population growth, annual | גידול אוכלוסייה שנתי | SP.POP.GROW |
| `life_exp` | float8 | yes |  | years | Life expectancy at birth, total | תוחלת חיים בלידה | SP.DYN.LE00.IN |
| `fertility` | float8 | yes |  | births per woman | Fertility rate | שיעור פריון | SP.DYN.TFRT.IN |
| `urban_pct` | float8 | yes |  | % | Urban population share | שיעור האוכלוסייה העירונית | SP.URB.TOTL.IN.ZS |
| `pop65_pct` | float8 | yes |  | % | Population aged 65 and over | בני 65 ומעלה | SP.POP.65UP.TO.ZS |
| `under5_mortality` | float8 | yes |  | per 1,000 births | Under-5 mortality | תמותת ילדים עד גיל 5 | SH.DYN.MORT |
| `health_spend_pct_gdp` | float8 | yes |  | % of GDP | Current health expenditure | הוצאה לאומית לבריאות | SH.XPD.CHEX.GD.ZS |
| `edu_spend_pct_gdp` | float8 | yes |  | % of GDP | Government expenditure on education | הוצאה ממשלתית לחינוך | SE.XPD.TOTL.GD.ZS |
| `internet_pct` | float8 | yes |  | % | Individuals using the Internet | משתמשי אינטרנט | IT.NET.USER.ZS |
| `mobile_per100` | float8 | yes |  | per 100 people | Mobile cellular subscriptions | מנויי סלולר | IT.CEL.SETS.P2 |
| `electricity_pct` | float8 | yes |  | % | Access to electricity | גישה לחשמל | EG.ELC.ACCS.ZS |
| `energy_pc` | float8 | yes |  | kg of oil equivalent | Energy use per capita | צריכת אנרגיה לנפש | EG.USE.PCAP.KG.OE |
| `forest_pct` | float8 | yes |  | % of land | Forest area | שטח יער | AG.LND.FRST.ZS |
| `co2_pc` | float8 | yes |  | t CO2e | CO2 emissions per capita | פליטת CO2 לנפש | EN.GHG.CO2.PC.CE.AR5 |
| `trade_pct_gdp` | float8 | yes |  | % of GDP | Trade, exports plus imports | סחר חוץ | NE.TRD.GNFS.ZS |
| `fdi_pct_gdp` | float8 | yes |  | % of GDP | Foreign direct investment, net inflows | השקעות זרות ישירות נטו | BX.KLT.DINV.WD.GD.ZS |
| `measures_present` | bigint | yes |  | count | How many of the 24 measures this row carries | כמה מתוך 24 המדדים יש בשורה | derived |
| `is_oecd` | text | yes |  |  |  |  |  |
| `gdp_pc_growth` | float8 | yes |  | % per year | GDP per capita growth against the previous year | צמיחת תמ"ג לנפש מול השנה הקודמת | derived from gdp_pc |
| `gdp_5y_change_pct` | float8 | yes |  | % over 5 years | GDP change against the same country five years earlier | שינוי בתמ"ג מול אותה מדינה חמש שנים קודם | derived from gdp_bn |
| `gdp_rank_world` | bigint | yes |  | rank | Rank by GDP within the year, 1 is largest | דירוג לפי תמ"ג בתוך השנה, 1 הוא הגדול | derived, window over year |
| `gdp_pc_rank_world` | bigint | yes |  | rank | Rank by GDP per capita within the year, 1 is highest | דירוג לפי תמ"ג לנפש בתוך השנה, 1 הוא הגבוה | derived, window over year |

### `world360.v_latest_year` (view)

Rows: 1. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |

### `world360.v_panel` (view)

Rows: 7812. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country` | text | yes |  | text | country name | שם המדינה | world360.country |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_group` | text | yes |  | text | income group, legacy column name | קבוצת הכנסה, שם עמודה מהגרסה הקודמת | world360.country |
| `geo_type` | text | yes |  | text | Country or Aggregate, legacy column | Country או Aggregate, עמודה מהגרסה הקודמת | derived |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `gdp_growth` | float8 | yes |  | % per year | GDP growth, annual | צמיחת תמ"ג שנתית | NY.GDP.MKTP.KD.ZG |
| `gdp_pc` | float8 | yes |  | US$ per person | GDP per capita, current prices | תמ"ג לנפש במחירים שוטפים | NY.GDP.PCAP.CD |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `life_exp` | float8 | yes |  | years | Life expectancy at birth, total | תוחלת חיים בלידה | SP.DYN.LE00.IN |
| `unemployment` | float8 | yes |  | % of labour force | Unemployment, total | אבטלה, סה"כ | SL.UEM.TOTL.ZS |
| `co2_pc` | float8 | yes |  | t CO2e | CO2 emissions per capita | פליטת CO2 לנפש | EN.GHG.CO2.PC.CE.AR5 |
| `inflation` | float8 | yes |  | % per year | Inflation, consumer prices | אינפלציה, מחירי צרכן | FP.CPI.TOTL.ZG |
| `weo_growth` | float8 | yes |  | % per year | IMF WEO real GDP growth. Empty in world360: not collected yet | צמיחת תמ"ג של קרן המטבע. ריק ב-world360: עוד לא נאסף | IMF WEO, not in this pipeline |
| `gov_debt` | float8 | yes |  | % of GDP | General government debt. Empty in world360: not collected yet | חוב ממשלתי. ריק ב-world360: עוד לא נאסף | IMF WEO, not in this pipeline |
| `hpi_real` | float8 | yes |  | index | Real house price index. Empty in world360: not collected yet | מדד מחירי דיור ריאלי. ריק ב-world360: עוד לא נאסף | BIS, not in this pipeline |
| `hdi` | float8 | yes |  | index 0-1 | Human Development Index. Empty in world360: not collected yet | מדד התפתחות אנושית. ריק ב-world360: עוד לא נאסף | UNDP, not in this pipeline |

### `world360.v_region_year` (view)

Rows: 252. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `countries` | bigint | yes |  | count | Number of countries in the group | מספר המדינות בקבוצה | derived |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `avg_gdp_pc` | float8 | yes |  | per person |  |  |  |
| `avg_life_exp` | float8 | yes |  |  |  |  |  |
| `avg_co2_pc` | float8 | yes |  | per person |  |  |  |
| `avg_internet_pct` | float8 | yes |  | % |  |  |  |

### `world360.v_year_completeness` (view)

Rows: 36. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `year` | int2 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `countries` | bigint | yes |  | count | Number of countries in the group | מספר המדינות בקבוצה | derived |
| `avg_measures` | numeric | yes |  | count | Average number of measures per country in the year | מספר מדדים ממוצע למדינה בשנה | derived |
| `min_measures` | bigint | yes |  | count | Fewest measures any country has in the year | המספר הנמוך ביותר של מדדים למדינה בשנה | derived |
| `max_measures` | bigint | yes |  | count | Most measures any country has in the year | המספר הגבוה ביותר של מדדים למדינה בשנה | derived |

## Schema `public`

Dashboard surface. `world360_panel` is the legacy view kept so an existing report does not break; two demo tables are left over from the Neon starter project.

### `public.playing_with_neon` (table)

Rows: not analysed. Size on disk: 32 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `value` | real | yes |  |  | the measured value | הערך הנמדד |  |

### `public.restaurant_tips` (table)

Rows: not analysed. Size on disk: 8 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `total_bill` | float8 | yes |  |  |  |  |  |
| `tip` | float8 | yes |  |  |  |  |  |
| `sex` | text | yes |  |  |  |  |  |
| `smoker` | text | yes |  |  |  |  |  |
| `day` | text | yes |  |  |  |  |  |
| `time` | text | yes |  |  |  |  |  |
| `size` | bigint | yes |  |  |  |  |  |

### `public.world360_panel` (view)

Rows: 8942. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country` | text | yes |  | text | country name | שם המדינה | world360.country |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_group` | text | yes |  | text | income group, legacy column name | קבוצת הכנסה, שם עמודה מהגרסה הקודמת | world360.country |
| `geo_type` | text | yes |  | text | Country or Aggregate, legacy column | Country או Aggregate, עמודה מהגרסה הקודמת | derived |
| `year` | int4 | yes |  | year | calendar year | שנה קלנדרית | publisher |
| `gdp_bn` | float8 | yes |  | US$ billions | GDP, current prices | תמ"ג במחירים שוטפים | NY.GDP.MKTP.CD / 1e9 |
| `gdp_growth` | float8 | yes |  | % per year | GDP growth, annual | צמיחת תמ"ג שנתית | NY.GDP.MKTP.KD.ZG |
| `gdp_pc` | float8 | yes |  | US$ per person | GDP per capita, current prices | תמ"ג לנפש במחירים שוטפים | NY.GDP.PCAP.CD |
| `population` | float8 | yes |  | people | Population, total | אוכלוסייה, סה"כ | SP.POP.TOTL |
| `life_exp` | float8 | yes |  | years | Life expectancy at birth, total | תוחלת חיים בלידה | SP.DYN.LE00.IN |
| `unemployment` | float8 | yes |  | % of labour force | Unemployment, total | אבטלה, סה"כ | SL.UEM.TOTL.ZS |
| `co2_pc` | float8 | yes |  | t CO2e | CO2 emissions per capita | פליטת CO2 לנפש | EN.GHG.CO2.PC.CE.AR5 |
| `inflation` | float8 | yes |  | % per year | Inflation, consumer prices | אינפלציה, מחירי צרכן | FP.CPI.TOTL.ZG |
| `weo_growth` | float8 | yes |  | % per year | IMF WEO real GDP growth. Empty in world360: not collected yet | צמיחת תמ"ג של קרן המטבע. ריק ב-world360: עוד לא נאסף | IMF WEO, not in this pipeline |
| `gov_debt` | float8 | yes |  | % of GDP | General government debt. Empty in world360: not collected yet | חוב ממשלתי. ריק ב-world360: עוד לא נאסף | IMF WEO, not in this pipeline |
| `hpi_real` | float8 | yes |  | index | Real house price index. Empty in world360: not collected yet | מדד מחירי דיור ריאלי. ריק ב-world360: עוד לא נאסף | BIS, not in this pipeline |
| `hdi` | float8 | yes |  | index 0-1 | Human Development Index. Empty in world360: not collected yet | מדד התפתחות אנושית. ריק ב-world360: עוד לא נאסף | UNDP, not in this pipeline |

## Schema `warehouse`

Multi-source release warehouse built by earlier work: one array-packed fact table per release, exploded by the `fact` view into 63.8M values across 18 datasets.

### `warehouse.annotation` (table)

Rows: 876876. Size on disk: 205112 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `source_series_code` | text | no | PK |  | series code at the publisher | קוד הסדרה אצל המפרסם |  |
| `source_geo_code` | text | no | PK |  | geography code at the publisher | קוד היחידה הגאוגרפית אצל המפרסם |  |
| `period_year` | int2 | no | PK | year | year the annotation refers to | השנה שההערה מתייחסת אליה |  |
| `note_kind` | text | no | PK |  | kind of annotation | סוג ההערה |  |
| `text_id` | int4 | no | PK, FK to `warehouse.annotation_text` | identifier | text identifier | מזהה טקסט |  |

### `warehouse.annotation_text` (table)

Rows: 230751. Size on disk: 67408 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `fingerprint` | text | no |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `body` | text | no |  |  | text body | גוף הטקסט |  |

### `warehouse.company` (table)

Rows: 3242. Size on disk: 576 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `source_entity_code` | text | no |  |  | entity code at the publisher | קוד הישות אצל המפרסם |  |
| `company_name` | text | no |  |  | company name | שם החברה |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `warehouse.company_disclosures` (view)

Rows: 19368. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `country` | text | yes |  | text | country name | שם המדינה | world360.country |
| `source_entity_code` | text | yes |  |  | entity code at the publisher | קוד הישות אצל המפרסם |  |
| `company_name` | text | yes |  |  | company name | שם החברה |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `reported_on` | date | yes |  |  | date the figure was reported | התאריך שבו הדוח פורסם |  |
| `currency` | char | yes |  |  | currency of the value | מטבע הערך |  |
| `value` | numeric | yes |  |  | the measured value | הערך הנמדד |  |
| `source_rank` | text | yes |  | rank | rank at the publisher | דירוג אצל המפרסם |  |
| `statement_url` | text | yes |  |  | link to the source statement | קישור לדוח המקור |  |

### `warehouse.company_revenue_fact` (table)

Rows: 19368. Size on disk: 6784 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `company_id` | int4 | no | PK, FK to `warehouse.company` | identifier |  |  |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `reported_on` | date | no | PK |  | date the figure was reported | התאריך שבו הדוח פורסם |  |
| `currency` | char | no | PK |  | currency of the value | מטבע הערך |  |
| `value` | numeric | no | PK |  | the measured value | הערך הנמדד |  |
| `source_rank` | text | no |  | rank | rank at the publisher | דירוג אצל המפרסם |  |
| `statement_url` | text | no | PK |  | link to the source statement | קישור לדוח המקור |  |

### `warehouse.comparable_company_revenue` (view)

Rows: 9586. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `country` | text | yes |  | text | country name | שם המדינה | world360.country |
| `source_entity_code` | text | yes |  |  | entity code at the publisher | קוד הישות אצל המפרסם |  |
| `company_name` | text | yes |  |  | company name | שם החברה |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `report_year` | int4 | yes |  | year |  |  |  |
| `currency` | char | yes |  |  | currency of the value | מטבע הערך |  |
| `revenue` | numeric | yes |  |  |  |  |  |
| `rank_within_sample` | bigint | yes |  |  |  |  |  |

### `warehouse.country` (table)

Rows: 248. Size on disk: 112 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country_code` | text | no | PK |  | country code | קוד מדינה |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `m49` | char | no |  |  | UN M49 code | קוד M49 של האו"ם |  |
| `iso2` | char | no |  | code | ISO 3166-1 alpha-2 code | קוד מדינה דו-אותי | World Bank country endpoint |
| `un_region` | text | yes |  |  | UN region | אזור לפי האו"ם |  |
| `un_region_code` | text | yes |  |  |  |  |  |
| `un_subregion` | text | yes |  |  | UN subregion | תת-אזור לפי האו"ם |  |
| `un_subregion_code` | text | yes |  |  |  |  |  |
| `un_intermediate_subregion` | text | yes |  |  | UN intermediate region | אזור ביניים לפי האו"ם |  |
| `un_intermediate_subregion_code` | text | yes |  |  |  |  |  |
| `source_release_id` | int4 | no | FK to `warehouse.release` | identifier | release the row came from | המהדורה שממנה הגיעה השורה |  |

### `warehouse.coverage` (table)

Rows: not analysed. Size on disk: 24 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `fact_values` | bigint | no |  |  |  |  |  |
| `fact_blocks` | bigint | no |  |  | number of fact blocks | מספר בלוקי עובדות |  |
| `series_count` | int4 | no |  | count | series in the release | סדרות במהדורה |  |
| `geo_count` | int4 | no |  | count | geographies in the release | יחידות גאוגרפיות במהדורה |  |
| `slice_count` | int4 | no |  | count | slices in the release | חיתוכים במהדורה |  |
| `min_period` | date | yes |  |  | earliest period | התקופה המוקדמת |  |
| `max_period` | date | yes |  |  | latest period | התקופה המאוחרת |  |

### `warehouse.coverage_register` (view)

Rows: 21. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `name` | text | yes |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | yes |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `api_or_download` | text | yes |  |  |  |  |  |
| `interface_type` | text | yes |  |  |  |  |  |
| `license` | text | yes |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | yes |  |  | licence address | כתובת הרישיון |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `published_on` | date | yes |  |  | publication date | תאריך פרסום |  |
| `source_fetched_at` | timestamptz | yes |  |  | when the source was fetched | מתי המקור נמשך |  |
| `loaded_at` | timestamptz | yes |  |  | when the release was loaded | מתי המהדורה נטענה |  |
| `fingerprint` | text | yes |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `manifest` | jsonb | yes |  |  | load manifest as json | מניפסט טעינה כ-json |  |
| `fact_values` | bigint | yes |  |  |  |  |  |
| `fact_blocks` | bigint | yes |  |  | number of fact blocks | מספר בלוקי עובדות |  |
| `series_count` | int4 | yes |  | count | series in the release | סדרות במהדורה |  |
| `geo_count` | int4 | yes |  | count | geographies in the release | יחידות גאוגרפיות במהדורה |  |
| `slice_count` | int4 | yes |  | count | slices in the release | חיתוכים במהדורה |  |
| `min_period` | date | yes |  |  | earliest period | התקופה המוקדמת |  |
| `max_period` | date | yes |  |  | latest period | התקופה המאוחרת |  |
| `notes` | text | yes |  |  | free-text notes | הערות חופשיות |  |
| `company_claims` | bigint | yes |  |  |  |  |  |
| `companies` | bigint | yes |  |  |  |  |  |
| `first_company_date` | date | yes |  |  |  |  |  |
| `latest_company_date` | date | yes |  |  |  |  |  |

### `warehouse.dataset` (table)

Rows: not analysed. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK |  | publisher code | קוד אצל המפרסם |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | no |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `interface_url` | text | no |  |  |  |  |  |
| `interface_type` | text | no |  |  |  |  |  |
| `license` | text | no |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | no |  |  | licence address | כתובת הרישיון |  |
| `notes` | text | no |  |  | free-text notes | הערות חופשיות |  |

### `warehouse.eu_membership` (table)

Rows: 248. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country_code` | text | no | PK, FK to `warehouse.country` |  | country code | קוד מדינה |  |
| `is_member` | boolean | no |  |  | membership flag | דגל חברות |  |
| `is_euro_area_member` | boolean | no |  |  | euro area membership flag | דגל חברות בגוש האירו |  |
| `observed_on` | date | no |  |  | date observed | תאריך התצפית |  |
| `source_release_id` | int4 | no | FK to `warehouse.release` | identifier | release the row came from | המהדורה שממנה הגיעה השורה |  |

### `warehouse.fact` (view)

Rows: 63797547. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_code` | text | yes |  |  |  |  |  |
| `series_name` | text | yes |  |  |  |  |  |
| `unit` | text | yes |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `frequency` | char | yes |  |  | publishing frequency | תדירות פרסום |  |
| `geography_code` | text | yes |  |  |  |  |  |
| `geography_name` | text | yes |  |  |  |  |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `geography_kind` | text | yes |  |  |  |  |  |
| `slice_code` | text | yes |  |  |  |  |  |
| `dimensions` | jsonb | yes |  |  | dimension combination as json | שילוב ממדים כ-json |  |
| `period` | date | yes |  |  | the period the value refers to | התקופה שאליה מתייחס הערך |  |
| `value` | float8 | yes |  |  | the measured value | הערך הנמדד |  |

### `warehouse.fact_block` (table)

Rows: not analysed. Size on disk: 0 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_current` (view)

Rows: 63796217. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_code` | text | yes |  |  |  |  |  |
| `series_name` | text | yes |  |  |  |  |  |
| `unit` | text | yes |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `frequency` | char | yes |  |  | publishing frequency | תדירות פרסום |  |
| `geography_code` | text | yes |  |  |  |  |  |
| `geography_name` | text | yes |  |  |  |  |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `geography_kind` | text | yes |  |  |  |  |  |
| `slice_code` | text | yes |  |  |  |  |  |
| `dimensions` | jsonb | yes |  |  | dimension combination as json | שילוב ממדים כ-json |  |
| `period` | date | yes |  |  | the period the value refers to | התקופה שאליה מתייחס הערך |  |
| `value` | float8 | yes |  |  | the measured value | הערך הנמדד |  |

### `warehouse.fact_release_1` (table)

Rows: 295552. Size on disk: 106320 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_10` (table)

Rows: not analysed. Size on disk: 144 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_11` (table)

Rows: 2684. Size on disk: 592 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_12` (table)

Rows: 1791. Size on disk: 400 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_13` (table)

Rows: 244. Size on disk: 400 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_14` (table)

Rows: 517. Size on disk: 248 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_15` (table)

Rows: 7812. Size on disk: 2704 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_16` (table)

Rows: 635. Size on disk: 144 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_17` (table)

Rows: 621. Size on disk: 144 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_18` (table)

Rows: not analysed. Size on disk: 16 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_2` (table)

Rows: 339660. Size on disk: 144416 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_20` (table)

Rows: 26314. Size on disk: 14024 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_21` (table)

Rows: 349. Size on disk: 456 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_22` (table)

Rows: not analysed. Size on disk: 16 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_3` (table)

Rows: 6467. Size on disk: 2032 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_4` (table)

Rows: 356309. Size on disk: 153656 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_5` (table)

Rows: 744. Size on disk: 152 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_6` (table)

Rows: 121. Size on disk: 96 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_7` (table)

Rows: 7344. Size on disk: 1128 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_8` (table)

Rows: 802. Size on disk: 336 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.fact_release_9` (table)

Rows: 615. Size on disk: 152 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | no | PK, FK to `warehouse.release_series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `geography_id` | int4 | no | PK, FK to `warehouse.release_geography` | identifier | the geography inside the release | היחידה הגאוגרפית בתוך המהדורה |  |
| `slice_id` | int4 | no | PK, FK to `warehouse.release_slice` | identifier | the slice (dimension combination) inside the release | החיתוך (שילוב הממדים) בתוך המהדורה |  |
| `start_month` | int4 | no |  |  | first month of the stored array | החודש הראשון של המערך |  |
| `step` | int2 | no |  |  | months between stored values | חודשים בין ערכים |  |
| `n_values` | int4 | no |  |  | number of stored values | מספר הערכים |  |
| `vals` | array | yes |  |  | the values, stored as an array | הערכים, שמורים כמערך |  |
| `ints` | array | yes |  |  | integer values, stored as an array | ערכים שלמים, שמורים כמערך |  |
| `divisor` | int4 | yes |  |  | scale factor applied to the stored values | מקדם קנה מידה לערכים |  |

### `warehouse.housing_price_levels` (view)

Rows: 5535. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_code` | text | yes |  |  |  |  |  |
| `series_name` | text | yes |  |  |  |  |  |
| `unit` | text | yes |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `frequency` | char | yes |  |  | publishing frequency | תדירות פרסום |  |
| `geography_code` | text | yes |  |  |  |  |  |
| `geography_name` | text | yes |  |  |  |  |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `geography_kind` | text | yes |  |  |  |  |  |
| `slice_code` | text | yes |  |  |  |  |  |
| `dimensions` | jsonb | yes |  |  | dimension combination as json | שילוב ממדים כ-json |  |
| `period` | date | yes |  |  | the period the value refers to | התקופה שאליה מתייחס הערך |  |
| `value` | float8 | yes |  |  | the measured value | הערך הנמדד |  |
| `currency` | text | yes |  |  | currency of the value | מטבע הערך |  |
| `priced_unit` | text | yes |  |  |  |  |  |
| `coverage` | text | yes |  |  |  |  |  |
| `compilation_method` | text | yes |  |  |  |  |  |
| `unit_multiplier` | text | yes |  |  |  |  |  |

### `warehouse.latest_release` (view)

Rows: 19. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `name` | text | yes |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | yes |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `api_or_download` | text | yes |  |  |  |  |  |
| `interface_type` | text | yes |  |  |  |  |  |
| `license` | text | yes |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | yes |  |  | licence address | כתובת הרישיון |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `published_on` | date | yes |  |  | publication date | תאריך פרסום |  |
| `source_fetched_at` | timestamptz | yes |  |  | when the source was fetched | מתי המקור נמשך |  |
| `loaded_at` | timestamptz | yes |  |  | when the release was loaded | מתי המהדורה נטענה |  |
| `fingerprint` | text | yes |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `manifest` | jsonb | yes |  |  | load manifest as json | מניפסט טעינה כ-json |  |
| `fact_values` | bigint | yes |  |  |  |  |  |
| `fact_blocks` | bigint | yes |  |  | number of fact blocks | מספר בלוקי עובדות |  |
| `series_count` | int4 | yes |  | count | series in the release | סדרות במהדורה |  |
| `geo_count` | int4 | yes |  | count | geographies in the release | יחידות גאוגרפיות במהדורה |  |
| `slice_count` | int4 | yes |  | count | slices in the release | חיתוכים במהדורה |  |
| `min_period` | date | yes |  |  | earliest period | התקופה המוקדמת |  |
| `max_period` | date | yes |  |  | latest period | התקופה המאוחרת |  |
| `notes` | text | yes |  |  | free-text notes | הערות חופשיות |  |

### `warehouse.market_index_annual` (view)

Rows: 2436. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_code` | text | yes |  |  |  |  |  |
| `series_name` | text | yes |  |  |  |  |  |
| `unit` | text | yes |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `frequency` | char | yes |  |  | publishing frequency | תדירות פרסום |  |
| `geography_code` | text | yes |  |  |  |  |  |
| `geography_name` | text | yes |  |  |  |  |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `geography_kind` | text | yes |  |  |  |  |  |
| `slice_code` | text | yes |  |  |  |  |  |
| `dimensions` | jsonb | yes |  |  | dimension combination as json | שילוב ממדים כ-json |  |
| `period` | date | yes |  |  | the period the value refers to | התקופה שאליה מתייחס הערך |  |
| `value` | float8 | yes |  |  | the measured value | הערך הנמדד |  |
| `is_oecd_member` | boolean | yes |  |  |  |  |  |
| `un_region` | text | yes |  |  | UN region | אזור לפי האו"ם |  |
| `un_subregion` | text | yes |  |  | UN subregion | תת-אזור לפי האו"ם |  |

### `warehouse.methodology_notes` (view)

Rows: 897396. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `source_series_code` | text | yes |  |  | series code at the publisher | קוד הסדרה אצל המפרסם |  |
| `source_geo_code` | text | yes |  |  | geography code at the publisher | קוד היחידה הגאוגרפית אצל המפרסם |  |
| `period_year` | int2 | yes |  | year | year the annotation refers to | השנה שההערה מתייחסת אליה |  |
| `note_kind` | text | yes |  |  | kind of annotation | סוג ההערה |  |
| `body` | text | yes |  |  | text body | גוף הטקסט |  |

### `warehouse.oecd_country_lookup` (view)

Rows: 248. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country_code` | text | yes |  |  | country code | קוד מדינה |  |
| `name` | text | yes |  |  | name as published | השם כפי שפורסם |  |
| `m49` | char | yes |  |  | UN M49 code | קוד M49 של האו"ם |  |
| `iso2` | char | yes |  |  | ISO alpha-2 country code | קוד מדינה דו-אותי |  |
| `un_region` | text | yes |  |  | UN region | אזור לפי האו"ם |  |
| `un_region_code` | text | yes |  |  |  |  |  |
| `un_subregion` | text | yes |  |  | UN subregion | תת-אזור לפי האו"ם |  |
| `un_subregion_code` | text | yes |  |  |  |  |  |
| `un_intermediate_subregion` | text | yes |  |  | UN intermediate region | אזור ביניים לפי האו"ם |  |
| `un_intermediate_subregion_code` | text | yes |  |  |  |  |  |
| `source_release_id` | int4 | yes |  | identifier | release the row came from | המהדורה שממנה הגיעה השורה |  |
| `is_oecd_member` | boolean | yes |  |  |  |  |  |
| `is_eu_member` | boolean | yes |  |  |  |  |  |
| `is_euro_area_member` | boolean | yes |  |  | euro area membership flag | דגל חברות בגוש האירו |  |
| `observed_on` | date | yes |  |  | date observed | תאריך התצפית |  |

### `warehouse.oecd_membership` (table)

Rows: 248. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `country_code` | text | no | PK, FK to `warehouse.country` |  | country code | קוד מדינה |  |
| `is_member` | boolean | no |  |  | membership flag | דגל חברות |  |
| `observed_on` | date | no |  |  | date observed | תאריך התצפית |  |
| `source_release_id` | int4 | no | FK to `warehouse.release` | identifier | release the row came from | המהדורה שממנה הגיעה השורה |  |

### `warehouse.provenance` (view)

Rows: 21. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `name` | text | yes |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | yes |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `api_or_download` | text | yes |  |  |  |  |  |
| `interface_type` | text | yes |  |  |  |  |  |
| `license` | text | yes |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | yes |  |  | licence address | כתובת הרישיון |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `published_on` | date | yes |  |  | publication date | תאריך פרסום |  |
| `source_fetched_at` | timestamptz | yes |  |  | when the source was fetched | מתי המקור נמשך |  |
| `loaded_at` | timestamptz | yes |  |  | when the release was loaded | מתי המהדורה נטענה |  |
| `fingerprint` | text | yes |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `manifest` | jsonb | yes |  |  | load manifest as json | מניפסט טעינה כ-json |  |
| `fact_values` | bigint | yes |  |  |  |  |  |
| `fact_blocks` | bigint | yes |  |  | number of fact blocks | מספר בלוקי עובדות |  |
| `series_count` | int4 | yes |  | count | series in the release | סדרות במהדורה |  |
| `geo_count` | int4 | yes |  | count | geographies in the release | יחידות גאוגרפיות במהדורה |  |
| `slice_count` | int4 | yes |  | count | slices in the release | חיתוכים במהדורה |  |
| `min_period` | date | yes |  |  | earliest period | התקופה המוקדמת |  |
| `max_period` | date | yes |  |  | latest period | התקופה המאוחרת |  |
| `notes` | text | yes |  |  | free-text notes | הערות חופשיות |  |

### `warehouse.release` (table)

Rows: not analysed. Size on disk: 128 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `dataset_code` | text | no | FK to `warehouse.dataset` |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | no |  |  | the vintage of the release | המהדורה |  |
| `fingerprint` | text | no |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `endpoint` | text | no |  |  | the endpoint that was called | הכתובת שנקראה |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `license` | text | no |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | no |  |  | licence address | כתובת הרישיון |  |
| `source_fetched_at` | timestamptz | no |  |  | when the source was fetched | מתי המקור נמשך |  |
| `loaded_at` | timestamptz | no |  |  | when the release was loaded | מתי המהדורה נטענה |  |
| `published_on` | date | yes |  |  | publication date | תאריך פרסום |  |
| `manifest` | jsonb | no |  |  | load manifest as json | מניפסט טעינה כ-json |  |

### `warehouse.release_geography` (table)

Rows: 3652. Size on disk: 1200 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `source_code` | text | no |  |  |  |  |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `iso3` | text | yes |  | code | ISO alpha-3 country code | קוד מדינה תלת-אותי | world360.country |
| `kind` | text | no |  |  |  |  |  |
| `region` | text | yes |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_group` | text | yes |  | text | income group, legacy column name | קבוצת הכנסה, שם עמודה מהגרסה הקודמת | world360.country |
| `metadata` | jsonb | no |  |  | extra publisher metadata as json | מטא-דאטה נוספת מהמפרסם כ-json |  |

### `warehouse.release_series` (table)

Rows: 2450. Size on disk: 6256 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `code` | text | no |  |  | publisher code | קוד אצל המפרסם |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `unit` | text | no |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | no |  | text | Topic label | תחום | world360.indicator |
| `definition` | text | no |  |  | definition as published | הגדרה כפי שפורסמה |  |
| `frequency` | char | no |  |  | publishing frequency | תדירות פרסום |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `metadata` | jsonb | no |  |  | extra publisher metadata as json | מטא-דאטה נוספת מהמפרסם כ-json |  |

### `warehouse.release_slice` (table)

Rows: 2230. Size on disk: 584 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `warehouse.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `code` | text | no |  |  | publisher code | קוד אצל המפרסם |  |
| `label` | text | no |  |  | human label | תווית קריאה |  |
| `dimensions` | jsonb | no |  |  | dimension combination as json | שילוב ממדים כ-json |  |

### `warehouse.series_catalog` (view)

Rows: 2450. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `release_id` | int4 | yes |  | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `series_id` | int4 | yes |  | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `series_code` | text | yes |  |  |  |  |  |
| `series_name` | text | yes |  |  |  |  |  |
| `unit` | text | yes |  |  | unit of measure | יחידת מידה |  |
| `topic` | text | yes |  | text | Topic label | תחום | world360.indicator |
| `definition` | text | yes |  |  | definition as published | הגדרה כפי שפורסמה |  |
| `frequency` | char | yes |  |  | publishing frequency | תדירות פרסום |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `metadata` | jsonb | yes |  |  | extra publisher metadata as json | מטא-דאטה נוספת מהמפרסם כ-json |  |

### `warehouse.source_gap` (table)

Rows: not analysed. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK |  | publisher code | קוד אצל המפרסם |  |
| `requested_measure` | text | no |  |  | the measure that was asked for | המדד שהתבקש |  |
| `status` | text | no |  | text | pass, warn or fail | pass, warn או fail | etl/validate.py |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `checked_on` | date | no |  |  | when the gap was checked | מתי הפער נבדק |  |
| `reason` | text | no |  |  | why the gap exists | הסיבה לפער |  |
| `next_requirement` | text | no |  |  | what is needed next | מה נדרש בהמשך |  |

## Schema `atlas`

A parallel fact model built by earlier work. Not read by the pipeline or the dashboard.

### `atlas.company` (table)

Rows: 928. Size on disk: 216 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `wikidata_id` | text | no |  | identifier |  |  |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `atlas.company_revenue` (table)

Rows: 1678. Size on disk: 224 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `atlas.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `economy_id` | int2 | no | PK, FK to `atlas.economy` | identifier |  |  |  |
| `company_id` | int4 | no | PK, FK to `atlas.company` | identifier |  |  |  |
| `report_year` | int2 | no | PK | year |  |  |  |
| `currency` | text | no | PK |  | currency of the value | מטבע הערך |  |
| `revenue` | numeric | no |  |  |  |  |  |

### `atlas.coverage` (table)

Rows: not analysed. Size on disk: 24 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `release_id` | int4 | no | PK, FK to `atlas.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |
| `facts` | bigint | no |  |  |  |  |  |
| `economies` | int4 | no |  |  |  |  |  |
| `first_period` | date | no |  |  |  |  |  |
| `latest_period` | date | no |  |  |  |  |  |

### `atlas.current_release` (view)

Rows: 14. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `id` | int4 | yes |  |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `loaded_at` | timestamptz | yes |  |  | when the release was loaded | מתי המהדורה נטענה |  |

### `atlas.dataset` (table)

Rows: not analysed. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK |  | publisher code | קוד אצל המפרסם |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | no |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `access_url` | text | no |  |  | access address | כתובת גישה |  |
| `license` | text | no |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | no |  |  | licence address | כתובת הרישיון |  |
| `methodology` | text | no |  |  | methodology note | הערת מתודולוגיה |  |

### `atlas.economy` (table)

Rows: 217. Size on disk: 48 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int2 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `code` | text | no | FK to `world_bank.economy` |  | publisher code | קוד אצל המפרסם |  |

### `atlas.observation` (table)

Rows: 2579037. Size on disk: 210640 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `economy_id` | int2 | no | PK, FK to `atlas.economy` | identifier |  |  |  |
| `series_release_id` | int4 | no | PK, FK to `atlas.series_release` | identifier |  |  |  |
| `period` | date | no | PK |  | the period the value refers to | התקופה שאליה מתייחס הערך |  |
| `value` | float8 | no |  | as indicator.unit | The measured value. A missing value is a missing row, never a zero | הערך הנמדד. ערך חסר הוא שורה חסרה, לא אפס | World Bank WDI / WHO GHO |

### `atlas.provenance` (view)

Rows: 15. A view holds no data of its own; size is the tables underneath.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | yes |  |  | dataset identifier | מזהה מערך נתונים |  |
| `name` | text | yes |  |  | name as published | השם כפי שפורסם |  |
| `provider` | text | yes |  |  | data provider | ספק הנתונים |  |
| `source_url` | text | yes |  |  | where the data came from | מאיפה הנתונים הגיעו |  |
| `access_url` | text | yes |  |  | access address | כתובת גישה |  |
| `license` | text | yes |  |  | licence as published | רישיון כפי שפורסם |  |
| `license_url` | text | yes |  |  | licence address | כתובת הרישיון |  |
| `methodology` | text | yes |  |  | methodology note | הערת מתודולוגיה |  |
| `vintage` | text | yes |  |  | the vintage of the release | המהדורה |  |
| `loaded_at` | timestamptz | yes |  |  | when the release was loaded | מתי המהדורה נטענה |  |
| `fingerprint` | text | yes |  |  | hash of the source file | טביעת אצבע של קובץ המקור |  |
| `facts` | bigint | yes |  |  |  |  |  |
| `economies` | int4 | yes |  |  |  |  |  |
| `first_period` | date | yes |  |  |  |  |  |
| `latest_period` | date | yes |  |  |  |  |  |

### `atlas.release` (table)

Rows: not analysed. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `dataset_code` | text | no | FK to `atlas.dataset` |  | dataset identifier | מזהה מערך נתונים |  |
| `vintage` | text | no |  |  | the vintage of the release | המהדורה |  |
| `source_sha256` | text | no |  |  |  |  |  |
| `loaded_at` | timestamptz | no |  |  | when the release was loaded | מתי המהדורה נטענה |  |

### `atlas.series` (table)

Rows: 352. Size on disk: 280 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `dataset_code` | text | no | FK to `atlas.dataset` |  | dataset identifier | מזהה מערך נתונים |  |
| `code` | text | no |  |  | publisher code | קוד אצל המפרסם |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `unit` | text | no |  |  | unit of measure | יחידת מידה |  |
| `category` | text | no |  |  | category | קטגוריה |  |
| `frequency` | text | no |  |  | publishing frequency | תדירות פרסום |  |
| `measure_kind` | text | no |  |  | kind of measure | סוג המדד |  |
| `definition` | text | no |  |  | definition as published | הגדרה כפי שפורסמה |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `atlas.series_release` (table)

Rows: 352. Size on disk: 96 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | int4 | no | PK |  | surrogate key inside the release | מפתח פנימי בתוך המהדורה |  |
| `series_id` | int4 | no | FK to `atlas.series` | identifier | the series inside the release | הסדרה בתוך המהדורה |  |
| `release_id` | int4 | no | FK to `atlas.release` | identifier | the release (vintage) this row belongs to | המהדורה שאליה השורה שייכת |  |

## Schema `world_bank`

A small earlier World Bank only build. Superseded by `world360`, kept for reference.

### `world_bank.dataset_release` (table)

Rows: not analysed. Size on disk: 32 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dataset_code` | text | no | PK |  | dataset identifier | מזהה מערך נתונים |  |
| `release_date` | date | no |  |  | release date | תאריך פרסום |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `world_bank.economy` (table)

Rows: 217. Size on disk: 72 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK |  | publisher code | קוד אצל המפרסם |  |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `region` | text | no |  | text | World Bank region | אזור לפי הבנק העולמי | world360.country |
| `income_group` | text | no |  | text | income group, legacy column name | קבוצת הכנסה, שם עמודה מהגרסה הקודמת | world360.country |

### `world_bank.gdp_forecast` (table)

Rows: 743. Size on disk: 192 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `economy_code` | text | no | PK |  |  |  |  |
| `edition_date` | date | no | PK |  | edition of the forecast | מהדורת התחזית |  |
| `year` | int2 | no | PK | year | calendar year | שנה קלנדרית | publisher |
| `value` | float8 | no |  |  | the measured value | הערך הנמדד |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `world_bank.indicator` (table)

Rows: 16. Size on disk: 64 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `code` | text | no | PK | code | Publisher indicator code, for example NY.GDP.MKTP.CD | קוד המדד אצל המפרסם, למשל NY.GDP.MKTP.CD | etl/config.py |
| `name` | text | no |  |  | name as published | השם כפי שפורסם |  |
| `display_name` | text | no |  |  |  |  |  |
| `definition` | text | no |  |  | definition as published | הגדרה כפי שפורסמה |  |
| `underlying_source` | text | no |  |  |  |  |  |
| `source_url` | text | no |  |  | where the data came from | מאיפה הנתונים הגיעו |  |

### `world_bank.observation` (table)

Rows: 43897. Size on disk: 5456 kB.

| Column | Type | Null | Key | Unit | Meaning (EN) | משמעות (HE) | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `economy_code` | text | no | PK, FK to `world_bank.economy` |  |  |  |  |
| `indicator_code` | text | no | PK, FK to `world_bank.indicator` | code | Measure, foreign key to world360.indicator | מדד, מפתח זר ל-world360.indicator | pipeline |
| `year` | int2 | no | PK | year | Completed calendar year. The current year is never loaded | שנת כספים שהסתיימה. השנה השוטפת לא נטענת | publisher |
| `value` | float8 | no |  | as indicator.unit | The measured value. A missing value is a missing row, never a zero | הערך הנמדד. ערך חסר הוא שורה חסרה, לא אפס | World Bank WDI / WHO GHO |

## Regenerate

```bash
export DATABASE_URL='postgresql://...'
python tools/build_data_dictionary.py
```
