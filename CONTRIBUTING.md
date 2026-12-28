# Contributing

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

python -m etl.run --dry-run --report run.json   # fetch + validate, writes nothing
python -m pytest -q                              # 8 unit tests, no network, no database
```

To refresh a database you own, set `DATABASE_URL` and drop `--dry-run`. The load is one transaction: a failed run writes nothing.

## Add an indicator

One line in `etl/config.py`:

```python
Indicator("NY.GDP.MKTP.PP.CD", "GDP, PPP, current international $", 'תמ"ג לפי כוח קנייה', "int'l $", "Economy", value_min=0),
```

Validation picks up the range, the coverage floor and the freshness expectation automatically, and the column appears in `world360.v_country_year` after the next run. If the column should also be in the dashboard's 18-column `world360.v_panel`, add it to `sql/002_world360_views.sql`.

## House rules

- The pipeline writes only inside the `world360` schema. Everything else on the branch belongs to other work and is read, never modified.
- A new derived column goes at the end of a view, never in the middle: other people's reports point at column names and positions.
- Anything that can silently change a number gets a check in `etl/validate.py`. A blocking check stops the load; a reconciliation finding only warns.
- Commit messages say what changed and why it matters, not which file was touched.
