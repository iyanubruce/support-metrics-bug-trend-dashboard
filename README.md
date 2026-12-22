# Support Metrics & Bug Trend SQL Dashboard

A support-analytics portfolio project showing how a Tier 2 support specialist turns raw ticket data into **SQL-backed metrics**, a **visual dashboard**, and a **one-page feedback brief** that tells Product and Engineering which bugs to fix first.

Built with **SQLite, SQL, and Python's standard library** — no API keys, no third-party packages, and no build step required. A Looker Studio-ready data package and report specification are included for publishing the dashboard in Google Looker Studio.

![Support Metrics & Bug Trend Dashboard](looker_studio/dashboard-screenshot.png)

**[Open the interactive dashboard preview](looker_studio/dashboard-preview.html)** · **[Read the 1-page Monthly Product Feedback Brief](brief/Monthly-Product-Feedback-Brief.md)**

## What this project demonstrates

- **Data literacy** — defining FRT, SLA breach rate, CSAT, and a transparent bug-priority score; separating signal (bug categories dragging CSAT) from noise (healthy how-to/billing categories).
- **SQL skills** — window functions for median/P90, CTEs, conditional aggregation, normalized tag joins, and month-over-month trend calculations.
- **Proactive product communication** — a concise monthly brief ranking the top 3 bugs with volume, trend, CSAT, FRT, open backlog, and concrete asks for Engineering.
- **BI readiness** — Looker Studio data sources, calculated-field definitions, chart-level report spec, and dashboard interactions.

## Headline findings (Sep–Nov 2026)

| Metric | Value |
| --- | ---: |
| Tickets analyzed | 500 |
| Avg First Response Time (FRT) | 40.4 min (median 32, P90 78) |
| Tickets over 60-min FRT SLA | 21.2% |
| Overall avg CSAT (1–5) | 3.22 across 461 rated responses |
| Lowest CSAT categories | Bug / Defect **2.52**, Performance & Reliability **2.54** |
| Highest CSAT categories | Feature Request **4.21**, How-To **4.14** |
| November SLA breach rate | **25.3%** (up from 19.4% in October) |

**Top 3 bugs Engineering should prioritize** (from `queries/06_engineering_priority_score.sql`):

| # | Tag | Tickets | Sep → Oct → Nov | Avg FRT | Avg CSAT | Priority score |
| ---: | --- | ---: | --- | ---: | ---: | ---: |
| 1 | `webhook-retry-storm` | 81 | 26 → 19 → **36** (+89.5% MoM) | 73.5 min | 2.20 | 574.7 |
| 2 | `csv-export-timeout` | 76 | 22 → 33 → 21 (−36.4% MoM) | 62.5 min | 2.35 | 330.0 |
| 3 | `sso-login-loop` | 37 | 8 → 15 → 14 (−6.7% MoM) | 63.5 min | 2.42 | 197.8 |

These three tags account for **194 of 254 bug-category tickets (76.4%)**.

## How it was built (mapped to the brief)

1. **Dataset — 500-row CSV.** `scripts/generate_dataset.py` generates a deterministic 500-ticket dataset (`data/support_tickets.csv`, seed `20261130`) modeled on the schema of the public CC0 Kaggle [Customer Support Ticket Dataset](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset), extended with normalized timestamps, categories, and recurring bug tags so FRT/CSAT/trend analysis is possible in SQL. A direct Kaggle download required sign-in; generating the CSV is the explicitly allowed alternative, and no customer or employer data is used.
2. **Database — SQLite (with Supabase/Postgres parity).** `scripts/load_sqlite.py` loads the CSV into `db/support_metrics.db` using [`db/schema.sql`](db/schema.sql), validates that `first_response_minutes` matches the timestamp delta, and normalizes pipe-delimited bug tags into a `ticket_tags` table. [`db/schema.postgres.sql`](db/schema.postgres.sql) provides the Supabase/PostgreSQL equivalent.
3. **SQL analyses.** Six queries in [`queries/`](queries/) compute FRT (avg/median/P90/% over 60-min SLA), CSAT by category, top recurring bug tags, monthly bug-tag trend, monthly KPIs, and the engineering priority score. PostgreSQL equivalents are in [`queries/postgres/`](queries/postgres/).
4. **Visual dashboard + 1-page brief.** [`looker_studio/dashboard-preview.html`](looker_studio/dashboard-preview.html) is a self-contained interactive dashboard rendered from the same SQLite data (filters, scorecards, charts, FRT table). [`looker_studio/LOOKER_STUDIO_SETUP.md`](looker_studio/LOOKER_STUDIO_SETUP.md), [`dashboard-spec.md`](looker_studio/dashboard-spec.md), and [`calculated_fields.md`](looker_studio/calculated_fields.md) give the exact steps to connect the CSVs to Looker Studio and rebuild the same report. The findings are written up in [`brief/Monthly-Product-Feedback-Brief.md`](brief/Monthly-Product-Feedback-Brief.md).

## Reproduce everything

Requires Python 3.9+ only.

```bash
python3 scripts/generate_dataset.py     # data/support_tickets.csv (500 rows)
python3 scripts/load_sqlite.py          # db/support_metrics.db + integrity check
python3 scripts/run_queries.py          # results/*.csv, metrics-summary.json, data/looker_bug_tags.csv
python3 scripts/build_dashboard_html.py # looker_studio/dashboard-preview.html
```

Then open [`looker_studio/dashboard-preview.html`](looker_studio/dashboard-preview.html) in a browser.

Query any metric directly:

```bash
sqlite3 -header -column db/support_metrics.db < queries/02_csat_by_category.sql
```

## Repository guide

| Path | Purpose |
| --- | --- |
| [`data/support_tickets.csv`](data/support_tickets.csv) | 500-row synthetic ticket dataset (source of truth) |
| [`data/looker_bug_tags.csv`](data/looker_bug_tags.csv) | Normalized ticket↔tag rows for Looker Studio (305 rows) |
| [`db/schema.sql`](db/schema.sql) / [`db/schema.postgres.sql`](db/schema.postgres.sql) | SQLite schema + Supabase/PostgreSQL equivalent |
| [`db/support_metrics.db`](db/support_metrics.db) | Preloaded SQLite database |
| [`queries/`](queries/) | Six SQL analyses (+ [`postgres/`](queries/postgres/) variants) |
| [`results/`](results/) | CSV output of each query + `metrics-summary.json` |
| [`looker_studio/`](looker_studio/) | Interactive preview, screenshot, Looker Studio setup, chart spec, calculated fields |
| [`brief/Monthly-Product-Feedback-Brief.md`](brief/Monthly-Product-Feedback-Brief.md) | 1-page monthly brief for Product & Engineering |
| [`scripts/`](scripts/) | Deterministic generator, SQLite loader, query runner, dashboard renderer |

## Data dictionary

| Column | Description |
| --- | --- |
| `ticket_id`, `customer_id` | Synthetic identifiers |
| `product_purchased`, `date_of_purchase` | Plan/product and purchase date |
| `ticket_created_at`, `first_response_at` | UTC timestamps (`YYYY-MM-DD HH:MM:SS`) |
| `ticket_type`, `ticket_category`, `ticket_priority`, `ticket_channel` | Classification and routing attributes |
| `ticket_subject`, `ticket_description` | Synthetic customer issue text |
| `bug_tags` | Pipe-delimited bug tags (normalized into `ticket_tags`) |
| `first_response_minutes` | Minutes from creation to first response; validated against timestamps |
| `resolved_at`, `resolution_hours` | Resolution timestamp and duration for closed tickets |
| `csat_rating` | 1–5 satisfaction score; `NULL` for open/unrated tickets |
| `ticket_status` | `Open` or `Closed` |

## Metric definitions

- **FRT:** `(first_response_at − ticket_created_at)` in minutes, recomputed in SQL from raw timestamps and rounded to 2 decimals before comparisons. SLA target assumed at **60 minutes**.
- **Median / P90 FRT:** window-function percentile approximations in SQLite (`ROW_NUMBER()` over ordered FRT); PostgreSQL variants use `percentile_cont`.
- **CSAT:** average `csat_rating` over rated tickets only; open/unrated tickets are excluded from averages but shown in ticket counts.
- **Recurring bug tags:** a ticket can carry multiple tags; `ticket_tags` gives one row per (ticket, tag). Tag counts are compared to unique bug-category tickets (so a multi-tag ticket contributes to each tag's count and percentages can sum above 100%).
- **Priority score:** `(2 × Nov tickets + 0.25 × total tickets) × (5 − avg CSAT) × (1 + avg FRT / 60)` — weights current-month volume, dissatisfaction, and response delay.

## Publishing to Looker Studio

The CSV extracts are ready to connect without any transformation inside Looker Studio:

1. Import `data/support_tickets.csv` and `data/looker_bug_tags.csv` into two Google Sheets tabs (or load `data/support_tickets.csv` into Supabase using `db/schema.postgres.sql`).
2. Create a Looker Studio report and connect both sheets as data sources.
3. Follow [`looker_studio/LOOKER_STUDIO_SETUP.md`](looker_studio/LOOKER_STUDIO_SETUP.md) and [`looker_studio/dashboard-spec.md`](looker_studio/dashboard-spec.md) to add the 5 scorecards, 4 charts, FRT table, and filters.
4. Publish the report and add the public link here.

> **Note on the published report:** the dataset and dashboard were built programmatically because Kaggle downloads and Looker Studio report creation require Google sign-in, which Google blocked inside the in-app browser ("This browser or app may not be secure"). The repo therefore ships the same dashboard as a verified local HTML preview plus the exact Looker Studio connection package above. Following the setup guide publishes the identical report in about five minutes.

## Dataset & privacy

- Fully synthetic data generated with a fixed seed; no real customers, companies, or support tickets.
- Schema modeled on the CC0 Kaggle `suraj520/customer-support-ticket-dataset`; not affiliated with Kaggle.
- The monthly brief and all findings are illustrative of support analytics practice, not real employer data.
