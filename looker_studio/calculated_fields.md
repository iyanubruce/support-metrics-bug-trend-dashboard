# Looker Studio Calculated Fields

Many fields below already exist as precomputed columns in `data/looker_tickets.csv` / `data/looker_bug_tags.csv` — listed here for reference and in case you connect raw tables instead. Create calculated fields in **Data source → Add field**.

**Precomputed columns added to `data/looker_tickets.csv`:** `frt_sla_met`, `sla_breach_flag` (1 when `frt_sla_met = 0`), `is_bug` (1 when `issue_type = 'bug'`), `is_backlog`, `is_resolved`, `is_high_urgent`, `is_satisfied`, `is_detractor`, `csat_rating`, `csat_score`, `month`, `symptom_tag`. In `data/looker_bug_tags.csv`: `frt_sla_met`, `sla_breach_flag`, `is_satisfied`, `is_backlog`, `is_high_urgent`, `reopened`.

## Core fields

| Field name | Formula (Looker Studio) | Type | Notes |
| --- | --- | --- | --- |
| `Month` | `LEFT(created_at, 7)` | Text | Or use the precomputed `month` column (`YYYY-MM`, sortable) |
| `FRT Minutes (modeled)` | `first_response_minutes` (direct) or `DATETIME_DIFF(PARSE_DATETIME("%Y-%m-%dT%H:%M:%S", first_response_at), PARSE_DATETIME("%Y-%m-%dT%H:%M:%S", created_at), MINUTE)` | Number | Derived in loader — label as modeled |
| `SLA Breach Flag` | `CASE WHEN frt_sla_met = 0 THEN 1 ELSE 0 END` | Number | `% FRT SLA breach` = `AVG(SLA Breach Flag) * 100` |
| `SLA Attainment Flag` | `frt_sla_met` (direct) | Number | `% FRT SLA attainment` = `AVG(frt_sla_met) * 100` |
| `CSAT Rating` | `csat_rating` (direct, already NULL when raw `csat_score = 0`) | Number | Never average raw `csat_score` — zeros mean “not rated” |
| `Satisfied Flag` | `is_satisfied` (direct) | Number | 1 when CSAT 4–5; NULL when unrated |
| `Detractor Flag` | `is_detractor` (direct) | Number | 1 when CSAT 1–2; NULL when unrated |
| `CSAT Response Rate` | `COUNT(csat_rating) / COUNT(ticket_id)` | Percent | 70.1% overall |
| `Is Backlog` | `is_backlog` (direct) | Number | `status IN ('open','in_progress','on_hold')` |
| `Is Bug` | `CASE WHEN issue_type = "bug" THEN 1 ELSE 0 END` | Number | Bug ticket filter |
| `High / Urgent Flag` | `is_high_urgent` (direct) | Number | `priority IN ('high','urgent')` |
| `High Urgent Priority Label` | `CASE WHEN priority = "urgent" THEN "Urgent" WHEN priority = "high" THEN "High" WHEN priority = "medium" THEN "Medium" ELSE "Low" END` | Text | Sortable priority order |
| `Issue Type Label` | `REPLACE(issue_type, "_", " ")` | Text | Display-friendly |
| `Product Area Label` | `REGEXP_REPLACE(product_area, "_", " ")` | Text | Display-friendly |

## Aggregations for scorecards

| Scorecard | Metric formula |
| --- | --- |
| Tickets | `COUNT(ticket_id)` (or `COUNT_DISTINCT(ticket_id)` on `bug_tags`) |
| Avg FRT (modeled) | `AVG(first_response_minutes)` |
| FRT SLA attainment % | `AVG(frt_sla_met) * 100` |
| Avg CSAT | `AVG(csat_rating)` |
| CSAT response rate | `COUNT(csat_rating) / COUNT(ticket_id)` |
| % Satisfied (4–5) | `AVG(is_satisfied) * 100` |
| Backlog % | `AVG(is_backlog) * 100` |
| Bug ticket count | `SUM(Is Bug)` |
| Bug share of tickets | `SUM(Is Bug) / COUNT(ticket_id)` |

## Bug Priority Index (BPI) in Looker Studio

BPI is easiest to pull from `results/06_engineering_priority_score.csv` as a lookup table, or compute in a blended chart:

```text
BPI = 100 * (
    0.40 * (COUNT(ticket_id) / MAX(COUNT(ticket_id) OVER ALL tags))
  + 0.20 * (AVG(is_high_urgent))
  + 0.20 * (AVG(is_backlog))
  + 0.10 * (AVG(reopened))
  + 0.10 * (1 - AVG(is_satisfied))
)
```

In a Looker Studio table on `bug_tags`, approximate relative volume with `COUNT(ticket_id) / 4186` (largest tag volume) and create component fields for each weighted term.

## Median and P90

Looker Studio has no native percentile aggregation. Use [`results/01_first_response_time.csv`](../results/01_first_response_time.csv) as a lookup sheet for the FRT detail table (exact SQLite window-function values: overall median 188.0 min, P90 656.0 min), or use `APPROX_QUANTILES(first_response_minutes, 100)[OFFSET(50)]` / `[OFFSET(90)]` if connecting through BigQuery.

## Bug-tag normalization

`looker_tickets.csv` carries `symptom_tag` (one value per ticket; all non-bug symptom tags for non-bug tickets too). For multi-tag systems prefer [`data/looker_bug_tags.csv`](../data/looker_bug_tags.csv) — one row per bug ticket and tag — and blend with `tickets` on `ticket_id` when ticket-level dimensions are needed.
