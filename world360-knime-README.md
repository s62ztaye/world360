# World360 — זרימת KNIME מחוברת ל-Neon

קובץ הזרימה: `world360-knime.knwf`

## מה זה עושה
קורא את ה-view `public.world360_panel` מבסיס הנתונים Neon (ענף הפיתוח) ומציג שלושה גרפים ושתי טבלאות. **קריאה בלבד** — כל השאילתות הן SELECT.

## איך מייבאים
1. מתקינים KNIME Analytics Platform (חינם) מ-knime.com — גרסה 5.x.
2. בתוכנה: `File > Import KNIME Workflow` → בוחרים את `world360-knime.knwf` → `Finish`.
3. פותחים את הזרימה ב-KNIME Explorer.

## מאיפה לוקחים את הסיסמה
1. נכנסים ל-console.neon.tech עם החשבון `tayer@g.jct.ac.il`.
2. פותחים את הפרויקט `wild-hat-42448244` ובוחרים את הענף `dev` (br-fragrant-meadow-bdc1ydy0).
3. `Connect` → בחיבור הישיר (לא pooled) מוצגים פרטי החיבור והסיסמה של המשתמש `neondb_owner`. אם הסיסמה לא מוצגת, אפשר לאפס אותה משם (`Reset password`).

## איך מריצים
1. לוחצים פעמיים על הצומת הראשון, `PostgreSQL Connector`.
2. מדביקים את הסיסמה בשדה Password (שם המשתמש `neondb_owner` כבר מוגדר) → `OK`.
3. מריצים את כל הזרימה: כפתור ההרצה בסרגל, או `Ctrl+F7` / מקש ימני → `Execute all`.
4. פותחים את הגרפים: מקש ימני על צומת הגרף → `Open view`.

## מה יש בזרימה (16 צמתים)
- **חיבור**: PostgreSQL Connector → DB Table Selector (`public.world360_panel`) → DB Reader.
- **ענף שנים**: GroupBy (סכום תמ"ג לפי שנה) → Sorter → Line Plot: תמ"ג עולמי לפי שנה, במיליארדי דולר.
- **ענף 2024**: DB Table Selector עם `WHERE year = 2024` → DB Reader → Column Filter → Sorter (לפי תמ"ג) → טבלת מדינות.
- **גרפים**: Scatter Plot — תמ"ג לנפש מול תוחלת חיים (2024), צביעה לפי אזור; Scatter Plot — תמ"ג לנפש מול פליטת CO2 לנפש (2024).
- **אזורים**: GroupBy לפי אזור (סכום תמ"ג ואוכלוסייה) → Sorter → טבלה.

## הערות
- הזרימה לא שומרת סיסמה. הסיסמה מוקלדת רק אצלך.
- אם מופיעה הודעת דרייבר חסר ב-PostgreSQL Connector: פותחים את הצומת ובוחרים בדרייבר `PostgreSQL 42.x (built-in)`.
- הנתונים: 217 מדינות לשנת 2024 (200 מהן עם תמ"ג). סכום התמ"ג העולמי 2024: 110,861.9 מיליארד דולר. ארה"ב 29,298.0, סין 18,729.7.
- שנים 2026–2031 קיימות בטבלה אבל בלי ערכי תמ"ג (רק תחזיות צמיחה), ולכן קו התמ"ג נעצר ב-2025.
