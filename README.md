# Support Metrics & Bug Trend SQL Dashboard

A support-analytics portfolio project showing how a Tier 2 support specialist turns raw ticket data into **SQL-backed metrics**, a **visual dashboard**, and a **one-page feedback brief** that tells Product and Engineering which bugs to fix first.

Built with **SQLite, SQL, and Python's standard library** — no API keys, no third-party packages, and no build step. A Looker Studio-ready data package and report specification are included for publishing the dashboard in Google Looker Studio.

![Support Metrics & Bug Trend Dashboard](looker_studio/dashboard-screenshot.png)

**[Open the interactive dashboard preview](looker_studio/dashboard-preview.html)** · **[Read the 1-page Monthly Product Feedback Brief](brief/Monthly-Product-Feedback-Brief.md)** · **[Methodology & metric definitions](docs/methodology.md)**

## Dataset

**100,000 technical IT support tickets** — [Synthetic IT Support Tickets](https://www.kaggle.com/datasets/ahsanneural/synthetic-it-support-tickets) by ahsanneural on Kaggle (CC BY 4.0), covering **Jan 2022 – Dec 2025**. The original Kaggle zip is committed at [`data/raw/synthetic-it-support-tickets.zip`](data/raw/synthetic-it-support-tickets.zip); see [`data/README.md`](data/README.md) for the full column reference and attribution.

- 7 technical product areas: `api_integration`, `analytics_dashboard`, `mobile_app`, `login_auth`, `billing`, `data_export`, `notifications`
- 8 issue types: `bug`, `performance`, `security_concern`, `account_access`, `billing_problem`, `feature_request`, `how_to`, `other`
- Priorities `urgent/high/medium/low`, SLA plans `platinum/gold/standard`, 5 statuses, CSAT 1–5 (with `0 = not rated`), resolution hours, reopen flag, channel, platform, region

### Two gaps in the raw data — handled transparently

1. **No reply timestamp** → the raw CSV has `created_at` and `agent_first_reply` text, but no FRT timestamp. The loader derives `ticket_frt` with a documented, deterministic seeded log-normal model by priority and SLA plan, labelled **modeled FRT** everywhere. Replace with real timestamps and every query keeps working unchanged.
2. **No tags column** → `ticket_tags` derives **symptom tags** from `issue_type` + `initial_message` keywords (e.g. `bug` + "not saving" → `data-not-saving`) and **component tags** from `product_area`. Exact rules: [`docs/data-dictionary.md`](docs/data-dictionary.md).

## Headline findings (100,000 tickets, Jan 2022 – Dec 2025)

| Metric | Value |
| --- | ---: |
| Avg First Response Time (modeled) | **289.1 min** (median 188, P90 656) |
| FRT SLA attainment (urgent 30m / high 2h / medium 8h / low 24h) | **93.6%** (breach 6.4%) |
| Urgent FRT SLA attainment | **80.8%** (weakest target) |
| Overall avg CSAT (1–5) | **3.20** across 70,059 rated responses (70.1% response rate) |
| % satisfied (4–5) / detractors (1–2) | **41.3%** / **29.5%** |
| Backlog (open + in_progress + on_hold) | **39,887 tickets (39.9%)**, of which 10,027 high/urgent |
| Lowest CSAT issue types | security_concern **2.80**, account_access **2.81**, performance **2.82**, billing_problem **2.83** |
| Highest CSAT issue types | how_to **3.74**, feature_request **3.72** |
| Latest month (Dec 2025 vs Nov 2025) | 2,129 tickets (+0.7%), CSAT 3.23 (+0.05), SLA attainment 93.2% (+0.3 pp), avg FRT 275.3 min (−23.9) |

**Top 3 bugs Engineering should prioritize** — Bug Priority Index (BPI) from [`queries/06_engineering_priority_score.sql`](queries/06_engineering_priority_score.sql):

| # | Bug tag | Tickets (% of 12,349 bugs) | Dec vs Nov 2025 | Avg FRT | Avg CSAT | Backlog | Reopen | BPI |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `data-not-saving` | 4,186 (33.9%) | 90 → 97 (+7.8%) | 289 min | 3.43 | 1,686 (40.3%) | 5.0% | **58.7** |
| 2 | `error-on-click` | 4,158 (33.7%) | 90 → 93 (+3.3%) | 283 min | 3.42 | 1,653 (39.8%) | 5.3% | **58.6** |
| 3 | `app-crash` | 4,005 (32.4%) | 80 → 83 (+3.8%) | 295 min | 3.43 | 1,582 (39.5%) | 4.8% | **56.4** |

The full asks, supporting signals, and next check-in are in the 1-page [`Monthly Product Feedback Brief`](brief/Monthly-Product-Feedback-Brief.md). *Totals above are all-time (matches `results/*.csv`); the dashboard preview defaults to 2025 (last 12 months) — switch **Period → All time** to match the all-time numbers.*

> **Synthetic-data caveat:** the dataset is templated and near-uniform across product areas, so tag differences are small (BPI 58.7 vs. 58.6 vs. 56.4). The deliverable is the reproducible method — the same queries rank real regressions on production helpdesk data.

## What this project demonstrates

- **Data literacy** — explicit metric definitions (FRT, per-priority SLA attainment, CSAT excluding `0 = unrated`, backlog, reopen rate, composite BPI), documented derivation for missing fields, and honest limitations.
- **SQL skills** — window functions (`ROW_NUMBER()` median/P90, `MAX() OVER ()` normalization), CTEs, conditional aggregation, normalized many-to-many tag joins, multi-scope fan-out via `UNION ALL`, dynamic latest/previous month bounds, and SQLite + PostgreSQL parity (`percentile_cont`).
- **BI readiness** — clean Looker Studio data sources, calculated-field definitions, dashboard spec, and a self-contained interactive HTML preview verified against the SQL outputs.
- **Proactive product communication** — a concise monthly brief with top 3 bugs, evidence, owner-ready asks, support actions, and a next check-in date.

## How it was built (mapped to the brief)

1. **Dataset — downloaded Kaggle CSV (100,000 rows).** The zip is committed at `data/raw/`; `scripts/load_sqlite.py` reads it directly (no manual extraction needed), validates the schema, loads `db/support_metrics.db`, derives `ticket_frt` and `ticket_tags` + `tag_catalog`, and runs integrity checks (FRT timestamp match, every ticket has a symptom tag, constraints).
2. **Database — SQLite (with Supabase/Postgres parity).** [`db/schema.sql`](db/schema.sql) creates `tickets`, `ticket_frt`, `ticket_tags`, `tag_catalog`, and the BI-ready `v_ticket_metrics` view. [`db/schema.postgres.sql`](db/schema.postgres.sql) + `load_sqlite.py --postgres-csv data/postgres_import` provide the Supabase/PostgreSQL path.
3. **SQL analyses.** Six queries in [`queries/`](queries/) compute FRT by scope (avg/median/P90/SLA), CSAT by issue type and product area, top recurring bug tags, monthly bug-tag trend, monthly KPIs, and the Bug Priority Index. PostgreSQL equivalents are in [`queries/postgres/`](queries/postgres/).
4. **Visual dashboard + 1-page brief.** [`looker_studio/dashboard-preview.html`](looker_studio/dashboard-preview.html) is a self-contained interactive dashboard (filters, scorecards, charts, tables) computed from all 100,000 tickets; [`LOOKER_STUDIO_SETUP.md`](looker_studio/LOOKER_STUDIO_SETUP.md), [`dashboard-spec.md`](looker_studio/dashboard-spec.md), and [`calculated_fields.md`](looker_studio/calculated_fields.md) give the exact steps to publish the same report in Looker Studio. The write-up is in [`brief/Monthly-Product-Feedback-Brief.md`](brief/Monthly-Product-Feedback-Brief.md).

## Reproduce everything

Requires Python 3.9+ only.

```bash
python3 scripts/load_sqlite.py       # builds db/support_metrics.db from data/raw/*.zip (~100k rows)
python3 scripts/run_queries.py       # results/*.csv, metrics-summary.json, data/looker_*.csv
python3 scripts/build_dashboard_html.py  # looker_studio/dashboard-preview.html
# optional: Supabase/PostgreSQL import CSVs
python3 scripts/load_sqlite.py --postgres-csv data/postgres_import
```

Then open [`looker_studio/dashboard-preview.html`](looker_studio/dashboard-preview.html) in a browser (period defaults to 2025; switch to **All time** for the full 48 months).

Query any metric directly:

```bash
sqlite3 -header -column db/support_metrics.db < queries/02_csat_by_category.sql
sqlite3 -header -column db/support_metrics.db < queries/06_engineering_priority_score.sql
```

## Repository guide

| Path | Purpose |
| --- | --- |
| [`data/raw/synthetic-it-support-tickets.zip`](data/raw/synthetic-it-support-tickets.zip) | Original Kaggle download (100,000 tickets, CC BY 4.0) |
| [`data/README.md`](data/README.md) | Dataset provenance, column reference, caveats, attribution |
| [`data/looker_bug_tags.csv`](data/looker_bug_tags.csv) | Normalized ticket↔bug-tag rows for Looker Studio (12,349 rows) |
| [`db/schema.sql`](db/schema.sql) / [`db/schema.postgres.sql`](db/schema.postgres.sql) | SQLite schema + Supabase/PostgreSQL equivalent |
| `db/support_metrics.db` | SQLite database generated by the loader (~90 MB; not committed to keep the repo lightweight) |
| [`queries/`](queries/) | Six SQL analyses (+ [`postgres/`](queries/postgres/) variants) |
| [`results/`](results/) | CSV output of each query + `metrics-summary.json` |
| [`looker_studio/`](looker_studio/) | Interactive preview, screenshot, Looker Studio setup, chart spec, calculated fields |
| [`brief/Monthly-Product-Feedback-Brief.md`](brief/Monthly-Product-Feedback-Brief.md) | 1-page December 2025 brief for Product & Engineering |
| [`docs/methodology.md`](docs/methodology.md) | Metric definitions, FRT model, limitations, SQL techniques |
| [`docs/data-dictionary.md`](docs/data-dictionary.md) | Table/column reference, tag rules, query output schemas |
| [`scripts/`](scripts/) | Loader, query runner, dashboard renderer (Python stdlib only) |
| [`resume/project-entry.md`](resume/project-entry.md) | Resume and LinkedIn copy |

## Metric definitions (summary)

- **FRT (modeled):** `first_response_at − created_at` in minutes; per-priority SLA targets (urgent 30m, high 2h, medium 8h, low 24h).
- **Median / P90 FRT:** `ROW_NUMBER()` window functions in SQLite; `percentile_cont` in PostgreSQL.
- **CSAT:** `AVG(csat_rating)` where `csat_rating = NULLIF(csat_score, 0)`; response rate 70.1%; unrated tickets excluded from averages but included in ticket counts.
- **Backlog:** `status IN ('open','in_progress','on_hold')`; **resolved:** `status = 'resolved'`.
- **Recurring bug tag:** symptom tag on `issue_type = 'bug'` tickets (from `ticket_tags`); each bug ticket has one tag.
- **BPI:** `100 × (0.40 × relative volume + 0.20 × high/urgent share + 0.20 × backlog share + 0.10 × reopen rate + 0.10 × (1 − satisfied rate))`.

Full definitions, FRT model parameters, and limitations: [`docs/methodology.md`](docs/methodology.md).

## Publishing to Looker Studio

The CSV extracts are ready to connect without any transformation inside Looker Studio:

1. Run `python3 scripts/load_sqlite.py && python3 scripts/run_queries.py` to generate `data/looker_tickets.csv` (100,000 rows) and refresh `data/looker_bug_tags.csv` (12,349 rows).
2. Import both CSVs into two tabs of a Google Sheet (or load them into Supabase using `db/schema.postgres.sql` and the generated `data/postgres_import/` CSVs).
3. Create a Looker Studio report and connect the sheets as data sources.
4. Follow [`looker_studio/LOOKER_STUDIO_SETUP.md`](looker_studio/LOOKER_STUDIO_SETUP.md) and [`looker_studio/dashboard-spec.md`](looker_studio/dashboard-spec.md) to add the 6 scorecards, 5 charts, tag table, and filters.
5. Publish the report and add the public link here.

> **Note:** publishing a live Looker Studio report requires Google sign-in, so this repo ships the verified local interactive preview, the screenshot, and the exact connection package. Replacing the screenshot with the published report and adding its public link takes only a few minutes.

## Dataset & privacy

- **Attribution:** “Synthetic IT Support Tickets” by ahsanneural (Muhammad Ahsan), Kaggle, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The raw zip is redistributed unmodified; derived tables and metrics are documented.
- Fully synthetic data — no real customers, companies, or support tickets. Not affiliated with Kaggle.
- FRT is a documented derived field, not a measured value from the raw data; the dashboard, brief, and SQL comments label it as modeled.
- The monthly brief and findings demonstrate the analytics workflow; validate against production helpdesk data before using for roadmap decisions.

## License

MIT (see [`LICENSE`](LICENSE)). Dataset license: CC BY 4.0 (see [`data/README.md`](data/README.md)).
