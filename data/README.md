# Data Sources

## Raw data (committed)

- [`raw/synthetic-it-support-tickets.zip`](raw/synthetic-it-support-tickets.zip) — original Kaggle download, 3.7 MB zip containing `synthetic_it_support_tickets.csv` (34.5 MB, 100,000 rows).
- **Dataset:** [Synthetic IT Support Tickets](https://www.kaggle.com/datasets/ahsanneural/synthetic-it-support-tickets) by **ahsanneural** (Muhammad Ahsan) on Kaggle.
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution is included in the project README and dashboard footer. The raw file is redistributed unmodified.
- **Coverage:** 100,000 synthetic technical IT support tickets, `2022-01-01` to `2025-12-30`, 20 columns.

| Column | Description |
| --- | --- |
| `ticket_id`, `customer_id` | Synthetic identifiers |
| `created_at` | Ticket creation timestamp (`YYYY-MM-DDTHH:MM:SS`, UTC) |
| `customer_segment` | `individual`, `small_business`, `enterprise`, `education`, `non_profit` |
| `channel` | `email`, `chat`, `phone_transcript`, `web_form`, `in_app` |
| `product_area` | `api_integration`, `analytics_dashboard`, `mobile_app`, `login_auth`, `billing`, `data_export`, `notifications` |
| `issue_type` | `bug`, `performance`, `security_concern`, `account_access`, `billing_problem`, `feature_request`, `how_to`, `other` |
| `priority` | `urgent`, `high`, `medium`, `low` |
| `status` | `resolved`, `closed_no_action`, `open`, `in_progress`, `on_hold` |
| `sla_plan` | `platinum`, `gold`, `standard` |
| `initial_message`, `agent_first_reply`, `resolution_summary` | Templated issue/response text (`resolution_summary` blank for unresolved tickets) |
| `resolution_time_hours` | Hours to resolution; NULL for the three unresolved statuses (39,887 rows) |
| `reopened`, `has_attachment` | 0/1 flags |
| `customer_sentiment` | `very_negative` … `very_positive` |
| `csat_score` | 0–5; **0 means not rated** (29,941 rows), not a zero score |
| `platform` | `web`, `ios`, `android`, `desktop_app`, `api_client` |
| `region` | `NA`, `EU`, `APAC`, `LATAM`, `MEA`; 19,997 rows NULL |

## Derived / generated files (reproducible, mostly not committed)

Run `python3 scripts/load_sqlite.py && python3 scripts/run_queries.py` to regenerate:

| File | Rows | Committed? | Use |
| --- | ---: | --- | --- |
| `db/support_metrics.db` | — | No (SQLite, ~90 MB, generated) | Database used by queries/dashboard; rebuild with `scripts/load_sqlite.py` |
| `looker_tickets.csv` | 100,000 | No (19 MB, generated) | Ticket-level Looker Studio/Google Sheets source |
| `looker_bug_tags.csv` | 12,349 | Yes (~944 KB) | Normalized ticket↔bug-tag rows for tag/trend charts |
| `results/*.csv` | small | Yes | Output of each SQL analysis |
| `results/metrics-summary.json` | small | Yes | Headline metrics for the brief/README |

## Data caveats handled by the loader

- **No reply timestamp in raw data** → `ticket_frt` is a documented deterministic derived table (modeled FRT). See [`docs/methodology.md`](../docs/methodology.md). Queries are production-shaped; replace with real timestamps unchanged.
- **No `tags` column** → `ticket_tags` is derived from `issue_type` + `initial_message` (symptom tags) and `product_area` (component tags). Exact rules are in [`docs/data-dictionary.md`](../docs/data-dictionary.md).
- **`csat_score = 0` means unrated** → normalized to `NULL` in `csat_rating` so averages are not diluted.
- **Synthetic dataset** → many dimensions are near-uniform by construction; treat findings as a demonstration of the analytics workflow, not real product signal.
