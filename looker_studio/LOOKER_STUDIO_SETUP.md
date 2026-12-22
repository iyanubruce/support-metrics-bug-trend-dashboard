# Looker Studio Connection & Report Setup

This repo is **Looker Studio-ready**. `scripts/run_queries.py` generates clean, BI-ready CSVs from the 100,000-ticket SQLite database so no string splitting or timestamp math is needed inside Looker Studio.

| File | Rows | Commit? | Use |
| --- | ---: | --- | --- |
| `data/looker_tickets.csv` | 100,000 | No — generated (19 MB) | Ticket-level source: FRT, CSAT, SLA, backlog, priority, issue type, product area |
| `data/looker_bug_tags.csv` | 12,349 | Yes (~944 KB) | Normalized bug ticket ↔ symptom tag rows for recurring-tag and trend charts |
| `results/01_first_response_time.csv` | 16 | Yes | SQL lookup for the FRT detail table (exact median / P90 — Looker Studio has no native percentile) |
| `results/05_monthly_kpis.csv` | 48 | Yes | Optional monthly lookup / validation |

> **Why normalized tag rows?** The raw dataset has no tags column; `ticket_tags` is derived in SQL during load. Looker Studio should chart `data/looker_bug_tags.csv` (one row per bug ticket and tag) and blend with `looker_tickets.csv` on `ticket_id` only if ticket-level dimensions are needed.

> **Modeled FRT disclosure:** `first_response_minutes` is derived in the loader (the raw CSV has no reply timestamp). In Looker Studio, name the scorecard **“Avg FRT (modeled)”** and keep the methodology note visible. See [`docs/methodology.md`](../docs/methodology.md).

## Option A — Google Sheets connector (free, fastest)

1. Run `python3 scripts/load_sqlite.py && python3 scripts/run_queries.py` to generate `data/looker_tickets.csv` and refresh `data/looker_bug_tags.csv`.
2. Go to <https://sheets.new> and create a spreadsheet named `Support Metrics & Bug Trend — Source`.
3. **File → Import → Upload** `data/looker_tickets.csv` into a sheet named `tickets` (100,000 rows × 29 columns ≈ 2.9M cells, within Google Sheets' 10M-cell limit).
4. Add a second sheet named `bug_tags` and import `data/looker_bug_tags.csv`.
5. Open <https://lookerstudio.google.com/> → **Create → Report** → **Add data → Google Sheets** → select the spreadsheet → **Use first row as header** → connect `tickets` (repeat for `bug_tags`; add a third source for `results/01_first_response_time.csv` if you want the exact median/P90 table).
6. Add calculated fields from [`calculated_fields.md`](calculated_fields.md) where useful (many flags are already precomputed columns).
7. Build the scorecards, charts, and tables in [`dashboard-spec.md`](dashboard-spec.md).
8. **Share → Anyone with the link → Viewer** (or **File → Publish to web**) and add the public link to the root `README.md`.

## Option B — Supabase PostgreSQL connector

1. Create a free project at <https://supabase.com/dashboard>.
2. Generate PostgreSQL import CSVs (with derived FRT + tags already computed):
   ```bash
   python3 scripts/load_sqlite.py --postgres-csv data/postgres_import
   ```
3. Open **SQL Editor** → paste [`db/schema.postgres.sql`](../db/schema.postgres.sql) → **Run**.
4. Import the four CSVs from `data/postgres_import/` (`tickets.csv`, `ticket_frt.csv`, `ticket_tags.csv`, `tag_catalog.csv`) via **Table Editor → Import**, or with `psql \copy` as documented at the top of `db/schema.postgres.sql`.
5. In Looker Studio → **Add data → PostgreSQL** (partner connector) → host `db.<project-ref>.supabase.co`, port `5432`, database `postgres`, user `postgres`, your password, **Enable SSL**. Prefer Option A for public portfolios so database credentials are never shared.
6. Query `v_ticket_metrics` (ticket-level) and `ticket_tags` (tags). Exact PostgreSQL SQL is in [`queries/postgres/`](../queries/postgres/).

## Report pages to recreate

| Page | Contents | Data source |
| --- | --- | --- |
| **Overview** | 6 scorecards, monthly volume + FRT SLA breach line/bar, CSAT by issue type, CSAT by product area | `tickets` |
| **Bugs & trends** | Top recurring bug tags table (share, FRT, CSAT, backlog, reopen, BPI), monthly bug-tag stacked bar, latest-vs-previous month delta | `bug_tags` (+ blend `tickets` on `ticket_id`) |
| **FRT & SLA detail** | FRT by issue type / priority / SLA plan table with avg, median, P90, SLA attainment % | `results/01_first_response_time.csv` lookup or BigQuery `APPROX_QUANTILES` |

## Data freshness

Re-run `python3 scripts/load_sqlite.py && python3 scripts/run_queries.py` to regenerate every CSV deterministically from the committed raw zip. In Looker Studio use **Resource → Manage data sources → Refresh** after replacing a Google Sheet (or configure scheduled refresh with the database connector).

## Screenshot for the README

[`dashboard-screenshot.png`](dashboard-screenshot.png) is a headless-Chrome capture of the local [`dashboard-preview.html`](dashboard-preview.html), which computes the same metrics from the full 100k dataset. Once you publish the Looker Studio report, replace the screenshot with the live report capture and add the public report link to the root README.
