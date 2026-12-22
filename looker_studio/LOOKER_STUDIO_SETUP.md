# Looker Studio Connection & Report Setup

This repo is **Looker Studio-ready**. Two clean CSV sources are generated from the SQLite database so no string splitting or date parsing is needed inside the BI tool:

| File | Rows | Use |
| --- | ---: | --- |
| [`data/support_tickets.csv`](../data/support_tickets.csv) | 500 | Ticket-level metrics: FRT, CSAT by category, monthly KPIs |
| [`data/looker_bug_tags.csv`](../data/looker_bug_tags.csv) | 305 | Normalized ticket↔tag rows for recurring bug tag and trend charts (blend on `ticket_id`) |

> **Why two sources?** Looker Studio does not natively explode pipe-delimited `bug_tags` into rows. Normalizing to one row per (ticket, tag) in SQL first is the standard BI pattern and keeps every chart accurate.

## Option A — Google Sheets connector (free, no database exposure)

1. Go to <https://sheets.new> and create a spreadsheet named `Support Metrics & Bug Trend — Source`.
2. **File → Import → Upload** `data/support_tickets.csv` into a sheet named `tickets`.
3. Add a second sheet named `bug_tags` and import `data/looker_bug_tags.csv`.
4. Open <https://lookerstudio.google.com/> → **Create → Report**.
5. In the right-hand **Data** panel → **Add data** → **Google Sheets** → select the spreadsheet → check **Use first row as header** → select `tickets` → **Connect**. Repeat for `bug_tags`.
6. Add the calculated fields from [`calculated_fields.md`](calculated_fields.md) if you want to keep derived metrics inside Looker Studio (optional — `frt_minutes` and `month` are already present in `looker_bug_tags.csv`, and `first_response_minutes` is in `support_tickets.csv`).
7. Build the charts exactly as specified in [`dashboard-spec.md`](dashboard-spec.md).
8. **Share → Add people / Anyone with the link → Viewer**, or **File → Publish to web** for a public portfolio link. Add the published URL to the root `README.md`.

## Option B — Supabase PostgreSQL connector (free Postgres tier)

1. Create a free project at <https://supabase.com/dashboard> (sign in with GitHub).
2. Open **SQL Editor** → paste [`db/schema.postgres.sql`](../db/schema.postgres.sql) → run.
3. **Table Editor → tickets → Import → CSV** → upload `data/support_tickets.csv` (map `date_of_purchase` to `date`, timestamps to `timestamptz`, leave `resolved_at`/`resolution_hours`/`csat_rating` blank as NULL). **After the import**, open **SQL Editor** and run [`db/populate_ticket_tags.postgres.sql`](../db/populate_ticket_tags.postgres.sql) to populate `ticket_tags` from the pipe-delimited `bug_tags` column.
4. In Looker Studio → **Add data** → search **PostgreSQL** (partner connector) → host `db.<project-ref>.supabase.co`, port `5432`, database `postgres`, user `postgres`, your password, **Enable SSL**. Enable connection sharing only if appropriate; otherwise prefer Option A for public portfolios so credentials are never shared.
5. Use `v_ticket_metrics` for ticket-level fields and join `ticket_tags` for bug tags. Equivalent PostgreSQL SQL is in [`queries/postgres/`](../queries/postgres/).

## Data freshness

Re-running `python3 scripts/generate_dataset.py && python3 scripts/load_sqlite.py && python3 scripts/run_queries.py` regenerates all CSVs deterministically. In Looker Studio use **Resource → Manage data sources → Refresh** after replacing a Google Sheet (or set a scheduled refresh for a database connector).

## Screenshot for your README

Once published, replace [`dashboard-screenshot.png`](dashboard-screenshot.png) with a screenshot of the live Looker Studio report (the current file shows the local preview used in `README.md`). A self-contained preview of the same charts is available at [`dashboard-preview.html`](dashboard-preview.html).
