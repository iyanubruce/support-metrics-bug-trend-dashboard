# Dashboard Specification

Matches the chart set and interactions in [`dashboard-preview.html`](dashboard-preview.html) and the SQL outputs in [`results/`](../results/).

## Layout (12-column grid)

```text
┌────────────────────────────────────────────────────────────────────────┐
│ Title + Period (2025 default / All time 2022–2025) + filters           │
│ Issue type · Priority · Channel · Product area                         │
├───────────┬───────────┬───────────┬───────────┬───────────┬────────────┤
│ Tickets   │ Avg FRT   │ FRT SLA   │ Avg CSAT  │ Backlog % │ Bug tickets│  (6 scorecards)
│           │ (modeled) │ attainment│           │           │            │
├───────────┴───────────┴───────────┴───────────┴───────────┴────────────┤
│ Monthly ticket volume (bars) + % FRT SLA breach (line)                 │
├──────────────────────────────────┬─────────────────────────────────────┤
│ CSAT by issue type (bar, asc)    │ CSAT by product area (bar)          │
├──────────────────────────────────┴─────────────────────────────────────┤
│ Top recurring bug tags table: tickets, % of bugs, MoM, FRT, CSAT,      │
│ satisfied %, high/urgent %, backlog, reopen %, BPI                    │
├──────────────────────────────────┬─────────────────────────────────────┤
│ Monthly bug-tag trend (stacked)  │ FRT by scope table (avg/med/P90/SLA)│
└──────────────────────────────────┴─────────────────────────────────────┘
```

## Widget definitions

| # | Widget | Data source | Dimensions | Metrics | Filter / sort | SQL equivalent |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Scorecard: Tickets | `tickets` | — | `COUNT(ticket_id)` | Date range | `05_monthly_kpis.sql` |
| 2 | Scorecard: Avg FRT (modeled) | `tickets` | — | `AVG(first_response_minutes)` | Date range; label as modeled | `01_first_response_time.sql` |
| 3 | Scorecard: FRT SLA attainment % | `tickets` | — | `AVG(frt_sla_met) * 100` | Date range | `01_first_response_time.sql` |
| 4 | Scorecard: Avg CSAT | `tickets` | — | `AVG(csat_rating)`, `COUNT(csat_rating)/COUNT(ticket_id)` | Non-null CSAT only | `02_csat_by_category.sql` |
| 5 | Scorecard: Backlog % | `tickets` | — | `AVG(is_backlog) * 100` | Date range | `05_monthly_kpis.sql` |
| 6 | Scorecard: Bug tickets | `tickets` | — | `SUM(Is Bug)`, `AVG(csat_rating)` on bugs | `issue_type = bug` | `03_top_recurring_bug_tags.sql` |
| 7 | Combo chart: Monthly volume & SLA breach | `tickets` | `month` | `COUNT(ticket_id)`, `AVG(SLA Breach Flag) * 100` | Date range | `05_monthly_kpis.sql` |
| 8 | Bar chart: CSAT by issue type | `tickets` | `issue_type` | `AVG(csat_rating)`, `COUNT(ticket_id)` | Non-null CSAT; sort ascending | `02_csat_by_category.sql` |
| 9 | Bar chart: CSAT by product area | `tickets` | `product_area` | `AVG(csat_rating)`, `COUNT(ticket_id)` | Non-null CSAT | `02_csat_by_category.sql` |
| 10 | Table: Top recurring bug tags | `bug_tags` (+ lookup `06` for BPI) | `tag` | tickets, `% of bugs`, latest vs prev month, avg FRT, avg CSAT, satisfied %, high/urgent %, backlog %, reopen %, BPI | `issue_type = bug`; sort by BPI desc | `03_top_recurring_bug_tags.sql`, `06_engineering_priority_score.sql` |
| 11 | Stacked bar: Monthly bug-tag trend | `bug_tags` | `month`, `tag` | `COUNT(ticket_id)` | Date range; top 3 tags | `04_monthly_bug_trend.sql` |
| 12 | Table: FRT by scope | `results/01_first_response_time.csv` (lookup) or `tickets` | `scope_type`, `scope` | tickets, avg / median / P90 FRT, SLA attainment % | Date range | `01_first_response_time.sql` |

## Interactive controls

- **Period / date range:** default **2025-01-01 → 2025-12-31** (last 12 months) or **All time** (2022–2025), bound to `created_at`.
- **Issue type** dropdown (`issue_type`).
- **Priority** dropdown (`priority`, ordered urgent → high → medium → low).
- **Channel** dropdown (`channel`).
- **Product area** dropdown (`product_area`).

## Notes & styling

- Light theme; primary `#2563eb`, SLA breach / low CSAT `#dc2626`, healthy `#059669`, warning `#d97706`.
- FRT targets are **per-priority** (`frt_target_minutes`): urgent 30m, high 2h, medium 8h, low 24h. Do not hard-code a single 60-minute threshold.
- Raw `csat_score = 0` means **not rated** (29.9% of tickets) — always use `csat_rating` (NULL when unrated) for averages and show the response rate (70.1%).
- Default view: **2025 (last 12 months)**; the full dataset spans 48 months (Jan 2022 – Dec 2025).
- Header note: *“100,000 synthetic IT support tickets (Kaggle, CC BY 4.0). FRT is modeled from priority + SLA plan because raw data has no reply timestamp; symptom tags are derived from issue_type + initial_message.”*
