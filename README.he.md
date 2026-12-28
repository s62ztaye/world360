# World360

**מחסן נתונים על מדינות שמתעדכן מעצמו, והדשבורד מעליו.**

[![Refresh World360 warehouse](https://github.com/s62ztaye/world360/actions/workflows/refresh.yml/badge.svg)](https://github.com/s62ztaye/world360/actions/workflows/refresh.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![PostgreSQL 18 on Neon](https://img.shields.io/badge/postgres-18_on_neon-336791)](https://neon.tech/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

24 מדדים ל-217 מדינות, משני מפרסמים רשמיים, נבדקים בכל ריצה ונכנסים ל-Postgres בתזמון קבוע. Looker Studio ו-KNIME קוראים מאותם views, כך שהדשבורד, הניתוח בשולחן העבודה וה-SQL מספרים אותו סיפור.

**English:** [README.md](README.md)

## ארכיטקטורה

![ארכיטקטורה וזרימת נתונים](docs/architecture.png)

שני מפרסמים מזינים תהליך פייתון. GitHub Actions מתוזמן מריץ אותו עם סוד אחד במאגר. התהליך בודק ואז כותב לסכימה אחת בטרנזקציה אחת. הצרכנים קוראים views, לא טבלאות. כל כתובת, שם אובייקט ומיקום סוד נמצאים בתרשים; אף ערך סוד לא.

## התחלה מהירה

```bash
git clone https://github.com/s62ztaye/world360.git
cd world360
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# משיכה מה-API הרשמי ובדיקות, בלי לכתוב כלום
python -m etl.run --dry-run --report run.json

# רענון בסיס נתונים בבעלותך
export DATABASE_URL='postgresql://user:pass@host/db?sslmode=require'
python -m etl.run --report run.json

# בדיקות: 8, בלי רשת ובלי בסיס נתונים
python -m pytest -q
```

ריצת הבדיקה לא צריכה שום אישור גישה, כי שני המקורות חינמיים ובלי מפתח API.

## דשבורד

![הדשבורד של World360](docs/screenshots/dashboard-overview.png)

*מקום לתמונה: דוח Looker Studio שנבנה על `world360.v_country_year`. רשימת הצילומים ב-[docs/screenshots](docs/screenshots).*

הדוח מסנן לפי מדינה ולפי חברות ב-OECD, ממיין כל מדד מהגבוה לנמוך, וקורא את שנת הייחוס מ-`world360.v_latest_year`, כך שלעולם לא מוצגת שנה חצי מלאה.

## מה יש במאגר

| נתיב | מה יש בו |
| --- | --- |
| `etl/` | התהליך: לקוחות מקור, טרנספורמציה, בדיקות, טעינה, CLI |
| `etl/config.py` | קטלוג המדדים, חלון השנים, רשימת OECD וערכי הייחוס |
| `sql/` | כל השאילתות בפרויקט, ראו הטבלה למטה |
| `tools/` | `build_data_dictionary.py`, שמייצר מחדש את מילון הנתונים מהקטלוג החי |
| `tests/` | בדיקות יחידה לטרנספורמציה ולבדיקות, בלי רשת ובלי בסיס נתונים |
| `knime/` | זרימת KNIME והמדריך שלה בעברית |
| `docs/` | תמונות ארכיטקטורה ו-ERD, מילון נתונים, החלטות, מקומות לתמונות |
| `.github/workflows/` | הרענון המתוזמן |

### השאילתות

| קובץ | מה יש בו |
| --- | --- |
| `sql/001_world360_schema.sql` | טבלאות, מפתחות והערות. אידמפוטנטי, מיושם בכל ריצה |
| `sql/002_world360_views.sql` | תשעת ה-views, כולל המדדים הנגזרים |
| `sql/010_extracts.sql` | כל משיכה שהתהליך מבצע, עם הכתובת המדויקת שנקראה והמקבילה מהמחסן |
| `sql/020_consumer_queries.sql` | מה Looker Studio ו-KNIME מריצים בפועל, שאילתה-שאילתה |
| `sql/030_analysis_queries.sql` | שתים-עשרה אנליזות מוכנות: דירוגים, פיצול OECD, מובילי צמיחה, פערי גישה, פליטות, מגמות אזור, בריאות נתונים |
| `sql/040_quality_queries.sql` | ה-SQL שמאחורי שכבת הבדיקות, כדי שכל אחד יוכל להריץ ידנית |

כולן קריאה בלבד, וכולן הורצו מול הענף החי ב-2026-12-28.

## מודל הנתונים

![דיאגרמת ישויות וקשרים](docs/erd-core.png)

| אובייקט | גרעין | גודל |
| --- | --- | --- |
| `world360.country` | שורה לכל כלכלה, אגרגטים מסומנים | 296 שורות |
| `world360.indicator` | שורה לכל מדד, עם יחידה וטווח סביר | 24 שורות |
| `world360.observation` | מדינה × מדד × שנה, בלי השלמת אפסים | 158,504 שורות |
| `world360.oecd_membership` | שורה לכל כלכלה, 38 ב-OECD | 296 שורות |
| `world360.etl_run`, `data_quality_check`, `source_snapshot` | יומן ריצות, תוצאות בדיקות, מקור | גדל כל שבוע |

מעליהן תשעה views. החשובים:

| View | מה מקבלים |
| --- | --- |
| `world360.v_country_year` | פאנל רחב, עמודה לכל מדד, ובנוסף `is_oecd`, `gdp_pc_growth`, `gdp_5y_change_pct`, `gdp_rank_world`, `gdp_pc_rank_world` |
| `world360.v_latest` | שורה לכל מדינה בשנת הייחוס, כרגע 2024 |
| `world360.v_latest_year` | שנת הייחוס עצמה, נגזרת משלמות הנתונים |
| `world360.v_data_quality` | 13 הבדיקות של הריצה האחרונה, מוכן לאריח בריאות נתונים |
| `world360.v_panel` | תחליף של 18 עמודות ל-`public.world360_panel` הישן |

פירוט עמודה-עמודה ב-[docs/data-dictionary.md](docs/data-dictionary.md): כל סכימה, טבלה, view ועמודה, עם סוג, יחידה, משמעות בעברית ובאנגלית, מקור ומפתחות. כל הענף, כולל הסכימות הוותיקות `warehouse` ו-`atlas`, ב-[docs/erd-inventory.png](docs/erd-inventory.png).

## מקורות הנתונים

| מפרסם | מערך | מה נלקח | מפתח |
| --- | --- | --- | --- |
| הבנק העולמי | World Development Indicators | 22 מדדים בכלכלה, חברה, טכנולוגיה, אנרגיה וסביבה | אין |
| ארגון הבריאות העולמי | Global Health Observatory | תוחלת חיים ותוחלת חיים בריאה, שני המינים | אין |

כל תצפית שומרת את המקור, זמן המשיכה וחתימת העדכון של המפרסם ב-`world360.source_snapshot`.

## בדיקות איכות

13 בדיקות רצות לפני שנכתב משהו. כשל חוסם עוצר את הטעינה ומשאיר את המחסן כמו שהיה.

| בדיקה | משפחה | חוסמת | מה היא תופסת |
| --- | --- | --- | --- |
| `country_iso3_unique`, `countries_present` | מבנה | כן | מדינות כפולות או חסרות |
| `fact_key_unique`, `fact_country_fk` | מבנה | כן | תצפיות כפולות, שורות יתומות |
| `fact_year_window` | מבנה | כן | שנה מחוץ ל-1990 עד השנה האחרונה שהסתיימה, כך שתחזית לא תיכנס |
| `indicator_not_empty`, `indicator_country_coverage` | כיסוי | כן / אזהרה | מדד שהפסיק להחזיר נתונים בשקט |
| `value_ranges` | סבירות | כן | ערכים בלתי אפשריים, למשל אחוז מעל 100 |
| `official_tripwires` | הצלבה | לא | סטייה מחמישה ערכים נעוצים של הבנק העולמי |
| `worldbank_vs_who` | הצלבה | לא | שני המפרסמים חולקים על אותה מדינה-שנה |
| `oecd_list_matches_published` | הצלבה | לא | רשימת OECD נעוצה בקוד מול `warehouse.oecd_membership` |
| `indicator_freshness`, `panel_newest_year` | עדכניות | לא | מפרסם שהפסיק לפרסם |

שני ממצאים שכדאי להכיר:

- **2025 עוד לא שמישה.** היא קיימת במקור אבל נושאת 11 מתוך 24 מדדים בממוצע, לעומת 18.8 ב-2024 ו-22 ב-2023. לכן שנת הייחוס של הדשבורד נגזרת מהנתונים ולא מהלוח שנה.
- **המפרסמים חלוקים על תוחלת חיים.** 4,439 שנות-מדינה ניתנות להשוואה; החציון של הפער 0.23 שנה, אבל 1,358 חורגות מ-1.5, והרפובליקה המרכז-אפריקאית, ניגריה וגיאנה סביב 10. זה הבדל מתודולוגי בין WHO לאומדני האו"ם שבהם משתמש הבנק העולמי. מדווח, לא מוסתר.

## אוטומציה

```yaml
on:
  schedule: [{ cron: "10 4 * * 1" }]   # ימי שני 04:10 UTC
  workflow_dispatch:                    # הרצה ידנית, עם מתג בדיקה בלבד
```

הריצה מתקינה תלויות, מריצה את בדיקות היחידה, מרעננת את המחסן, כותבת סיכום לעמוד ה-Actions ושומרת את דוח ה-JSON כארטיפקט. צריך סוד אחד:

| סוד | מה הוא מכיל |
| --- | --- |
| `DATABASE_URL` | מחרוזת חיבור לענף ה-dev ב-Neon |

## תיעוד

| מסמך | תוכן |
| --- | --- |
| [docs/data-dictionary.md](docs/data-dictionary.md) | כל טבלה ו-view, עמודה-עמודה |
| [docs/decisions.md](docs/decisions.md) | מה נבחר, מה נשאר בחוץ, למה, ויומן שינויים |
| [knime/README.he.md](knime/README.he.md) | זרימת KNIME בעברית, כולל מאיפה לוקחים את הסיסמה |
| [CONTRIBUTING.md](CONTRIBUTING.md) | איך מריצים, איך מוסיפים מדד, כללי בית |

## מגבלות ידועות

- `public.world360_panel` הוא legacy. הוא מערבב נתוני אמת עם תחזיות קרן המטבע ל-2031, ולכן `gdp_bn` ריק שם ל-2026-2031. שום דבר חדש לא קורא ממנו: KNIME עברה ל-`world360.v_panel` ול-`world360.v_latest`, ו-Looker קורא `world360.v_country_year`. החלפת ה-view הציבורי היא `create or replace` אחד, שנשאר להחלטה מפורשת כדי לא לשבור דוח חי באמצע עבודה.
- בענף ה-dev נותרו כ-78 MiB פנויים בתוכנית החינמית. `world360` תופס 23 MB, והטעינה מרוקנת לפני הכנסה, כך שרענון לא מגדיל את הטביעה.
- 24 מדדים הם איזון מכוון: מספיק עומק לדשבורד מגוון, מספיק קל כדי להישאר מהיר. `world360.v_coverage` מראה בדיוק איזו מדינה-שנה דקה.

## רישיון וייחוס

הקוד תחת [MIT](LICENSE). הנתונים שייכים למפרסמים שלהם: תנאי השימוש של הבנק העולמי ושל WHO. הפרויקט לא מפיץ דבר שלא נמשך מה-API הציבורי שלהם.
