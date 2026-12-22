# Dashboard Specification

Matches the exact chart set in [`dashboard-preview.html`](dashboard-preview.html) and the SQL outputs in [`results/`](../results/).

## Layout (12-column grid)

```text
┌──────────────────────────────────────────────────────────────┐
│ Title + date range filter (2026-09 .. 2026-11) + category    │
├───────────┬───────────┬───────────┬───────────┬──────────────┤
│ Tickets   │ Avg FRT   │ FRT >60m  │ Avg CSAT  │ Open tickets │  (scorecards)
├───────────┴───────────┴───────────┴───────────┴──────────────┤
│ Monthly KPI trend (line): tickets & % FRT SLA breach         │
├──────────────────────────────┬───────────────────────────────┤
│ CSAT by category (bar)       │ Top recurring bug tags (bar)  │
├──────────────────────────────┴───────────────────────────────┤
│ Monthly bug-tag trend (stacked bar)                          │
├──────────────────────────────────────────────────────────────┤
│ FRT detail by scope (table): avg / median / P90 / >60m %     │
└──────────────────────────────────────────────────────────────┘
```

## Widget definitions

| # | Widget | Data source | Dimensions | Metrics | Filter | SQL equivalent |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Scorecard: Total tickets | `tickets` | — | `COUNT(ticket_id)` | Date range | `05_monthly_kpis.sql` |
| 2 | Scorecard: Avg FRT (min) | `tickets` | — | `AVG(first_response_minutes)` | Date range | `01_first_response_time.sql` |
| 3 | Scorecard: FRT > 60m (%) | `tickets` | — | `AVG(SLA_Breach_Flag) * 100` | Date range | `01_first_response_time.sql` |
| 4 | Scorecard: Avg CSAT | `tickets` | — | `AVG(csat_rating)` | Non-null CSAT | `02_csat_by_category.sql` |
| 5 | Scorecard: Open tickets | `tickets` | — | `COUNT(ticket_id)` | `ticket_status = Open` | `05_monthly_kpis.sql` |
| 6 | Line chart: Monthly volume & SLA breaches | `tickets` | `Month` | `COUNT(ticket_id)`, `AVG(SLA_Breach_Flag)*100` | Date range | `05_monthly_kpis.sql` |
| 7 | Bar chart: CSAT by category | `tickets` | `ticket_category` | `AVG(csat_rating)`, `COUNT(ticket_id)` | Non-null CSAT; sort ascending | `02_csat_by_category.sql` |
| 8 | Horizontal bar: Top recurring bug tags | `bug_tags` | `tag` | `COUNT(ticket_id)`, `AVG(csat_rating)`, `AVG(frt_minutes)` | `tag` non-null; sort by count desc | `03_top_recurring_bug_tags.sql` |
| 9 | Stacked bar: Monthly bug-tag trend | `bug_tags` | `month`, `tag` | `COUNT(ticket_id)` | Date range | `04_monthly_bug_trend.sql` |
| 10 | Table: FRT by scope | `tickets` | `ticket_category`, `ticket_priority` | `AVG`, median, P90, `% > 60m` | Date range | `01_first_response_time.sql` |

## Interactive controls

- **Date range picker** bound to `ticket_created_at` (default: last 3 months of the dataset, `2026-09-01` – `2026-11-30`).
- **Category filter** (dropdown, multi-select) bound to `ticket_category`.
- **Channel filter** (dropdown) bound to `ticket_channel`.
- **Bug tag filter** (dropdown) bound to `tag` from `bug_tags`, applied to widgets 8–9.

## Styling

- Light theme, accent `#2563eb` (primary), `#dc2626` (SLA breach / low CSAT), `#059669` (healthy CSAT).
- Sort categorical bars by metric (CSAT ascending to surface problems first; bug tags descending by volume).
- Add a header note: *"Synthetic 500-ticket dataset modeled on CC0 Kaggle schema; SLA target = 60 minutes first response."*
