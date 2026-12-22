# Methodology & Metric Definitions

This document explains exactly how every number in `results/`, the dashboard, and the Monthly Product Feedback Brief is produced — including the two derived fields required because the raw Kaggle CSV lacks them.

## 1. Dataset

| | |
| --- | --- |
| Source | [Synthetic IT Support Tickets](https://www.kaggle.com/datasets/ahsanneural/synthetic-it-support-tickets) by ahsanneural (Kaggle, CC BY 4.0) |
| Size | 100,000 tickets, 20 columns, `2022-01-01` → `2025-12-30` |
| Domain | Technical IT support: 7 product areas (API integration, data export, analytics dashboard, mobile app, login/auth, billing, notifications) and 8 issue types (`bug`, `performance`, `security_concern`, `account_access`, `billing_problem`, `feature_request`, `how_to`, `other`) |
| Nature | Synthetic / templated helpdesk data (no real customers). Distributions are close to uniform by design. |

## 2. Raw data gaps and how they are handled

### 2.1 First Response Time (FRT) — modeled

The raw CSV has `created_at`, the `agent_first_reply` text, and `resolution_time_hours`, but **no reply timestamp**. FRT cannot be measured natively. Because the source is a synthetic helpdesk dataset, the loader derives a deterministic first-response timestamp per ticket and records it in the `ticket_frt` table with `derivation_method = 'seeded-lognormal-by-priority-and-sla-plan-v1'`.

For each ticket:

```text
seed       = first 16 hex chars of SHA-256(ticket_id) → Python random.Random(seed)
median_min = priority median: urgent 20, high 60, medium 180, low 420
sigma      = urgent 0.55, high 0.60, medium 0.65, low 0.70
multiplier = SLA plan: platinum 0.75, gold 0.90, standard 1.0
minutes    = round(clamp(exp(Normal(ln(median_min), sigma)) * multiplier, 2, 2880))
first_response_at = created_at + minutes
```

| Priority | Median FRT (before SLA-plan multiplier) | Sigma | SLA target |
| --- | ---: | ---: | ---: |
| `urgent` | 20 min | 0.55 | 30 min |
| `high` | 60 min | 0.60 | 2 hours |
| `medium` | 180 min | 0.65 | 8 hours |
| `low` | 420 min | 0.70 | 24 hours |

`frt_sla_met = 1` when `first_response_minutes <= frt_target_minutes`. The loader verifies `first_response_at - created_at` matches `first_response_minutes` for every row (`ABS(diff) <= 0.02` min).

**Production note:** every query joins `ticket_frt` and reads `first_response_minutes` / `frt_target_minutes`. To use a real helpdesk export, populate `ticket_frt` with the actual first-agent-reply timestamp and your SLA targets — no SQL changes are required. The dashboard and README label FRT as *modeled* throughout.

### 2.2 Recurring bug tags — derived from message text

The raw CSV has no `tags` column. `ticket_tags` normalizes two tag families:

- **Symptom tags** (what the customer reported), derived from `issue_type` + keyword rules on `initial_message`.
- **Component tags** (which product area), derived from `product_area` (underscores → hyphens, e.g. `api_integration` → `api-integration`).

**"Recurring bug tags"** in this project = symptom tags on tickets where `issue_type = 'bug'`:

| `issue_type` | Message contains | Symptom tag | Tickets (all time) |
| --- | --- | --- | ---: |
| `bug` | "not saving" | `data-not-saving` | 4,186 |
| `bug` | "error message" | `error-on-click` | 4,158 |
| `bug` | "crashing" | `app-crash` | 4,005 |

The loader raises an error if any message fails to map, and asserts every ticket has exactly one symptom tag. Full tag rules and labels for all 8 issue types are in [`docs/data-dictionary.md`](data-dictionary.md).

## 3. Metric definitions

| Metric | Definition | Notes |
| --- | --- | --- |
| **FRT (avg / median / P90)** | `first_response_minutes` from `v_ticket_metrics` | Modeled in this dataset. SQLite median/P90 use `ROW_NUMBER()` window functions; PostgreSQL variants use `percentile_cont`. |
| **FRT SLA attainment** | `AVG(frt_sla_met) × 100` | Target is per-priority (`frt_target_minutes`), not a single flat threshold. `frt_sla_breach_pct = 100 − attainment`. |
| **CSAT rating** | `NULLIF(csat_score, 0)` | Raw `csat_score = 0` means *not rated* (29,941 tickets / 29.9%). Never averaged as zero. |
| **CSAT response rate** | `COUNT(csat_rating) / COUNT(*) × 100` | Overall 70.1%. |
| **% satisfied (4–5)** | `AVG(is_satisfied) × 100` over rated tickets | `NULL` for unrated tickets so SQL `AVG` ignores them. |
| **% detractors (1–2)** | `AVG(is_detractor) × 100` over rated tickets | |
| **Resolved %** | `% of tickets with status = 'resolved'` | Other statuses: `closed_no_action`, `open`, `in_progress`, `on_hold`. |
| **Backlog** | `status IN ('open', 'in_progress', 'on_hold')` | 39,887 tickets (39.9% overall); 10,027 are high/urgent. |
| **High/urgent share** | `% of tickets with priority IN ('high', 'urgent')` | Priorities are `urgent`, `high`, `medium`, `low`. |
| **Reopen rate** | `AVG(reopened) × 100` | `reopened` ∈ {0, 1}. |
| **Recurring bug tag count** | `COUNT(*)` in `ticket_tags` joined to `v_ticket_metrics` where `issue_type = 'bug'` | Each bug ticket has one symptom tag, so shares sum to 100%. |
| **MoM %** | `(latest_month_tickets − prev_month_tickets) / prev_month_tickets × 100` | Latest month is discovered dynamically from `MAX(month)` (2025-12), previous is computed as the prior month (2025-11). |
| **Bug Priority Index (BPI, 0–100)** | `100 × (0.40 × tag_tickets / max_tag_tickets + 0.20 × high_urgent_share + 0.20 × backlog_share + 0.10 × reopen_rate + 0.10 × (1 − satisfied_rate))` | Transparent, tunable weights. Sort key for the Monthly Product Feedback Brief (SQL: `queries/06_engineering_priority_score.sql`). |

## 4. Data quality checks (run by `scripts/load_sqlite.py`)

1. Raw CSV header matches the expected 20 columns.
2. 100,000 tickets and 100,000 `ticket_frt` rows loaded.
3. FRT timestamp difference matches `first_response_minutes` for every ticket.
4. Every ticket has a symptom tag; unmapped `initial_message` values raise an error during load.
5. `csat_score` constrained to `0..5`; `reopened` / `has_attachment` constrained to `0/1`; `frt_sla_met` constrained to `0/1`.
6. `region` and `resolution_summary` blanks converted to `NULL` (not empty strings).

## 5. SQL techniques demonstrated

- **Window functions:** `ROW_NUMBER()` for median/P90 (`01`), `ROW_NUMBER()` ranking (`06`), `MAX(tickets) OVER ()` for relative-volume normalization (`06`).
- **CTEs & layered aggregations:** per-tag base aggregation then scoring (`06`), multi-scope fan-out (`01`, `02`).
- **Conditional aggregation:** `AVG(CASE WHEN …)` / `SUM(CASE WHEN month = …)` for shares and latest-vs-previous month counts.
- **Normalized many-to-many join:** `ticket_tags` instead of parsing delimited strings in every query.
- **Dynamic date bounds:** latest/previous month discovered from `MAX(month)` instead of hard-coded months.
- **Portable view layer:** `v_ticket_metrics` normalizes CSAT `0 → NULL` and centralizes derived flags for SQL, Looker Studio, and the dashboard.
- **Dialect parity:** identical analyses written for SQLite (`queries/*.sql`) and PostgreSQL (`queries/postgres/*.sql`), including `percentile_cont`.

## 6. Limitations (read before using findings)

- **Synthetic data:** the dataset is templated and near-uniform across product areas and priorities; month-over-month changes and tag differences are small noise, not real regressions. The project demonstrates the workflow; production conclusions require production data.
- **FRT is modeled:** values reflect the documented priority/SLA model, not real agent behavior. Do not present them as measured customer outcomes.
- **CSAT coverage quirk:** raw CSAT is populated on ~70% of tickets across every status (including open tickets). We excluded `0` as *unrated* but did not filter to resolved tickets for CSAT; note this when comparing to a real helpdesk where CSAT is only collected after closure.
- **No native tags:** symptom tags are derived from message templates; a real system should use helpdesk tags or an NLP classifier validated against agent labels.
- **Unresolved tickets:** 39,887 tickets have no `resolution_time_hours` by design; resolution-duration metrics apply only to resolved/closed tickets.
- **Missing region:** 19,997 rows (~20%) have no region; excluded from region breakdowns.
