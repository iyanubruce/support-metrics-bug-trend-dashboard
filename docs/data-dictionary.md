# Data Dictionary

SQLite schema: [`db/schema.sql`](../db/schema.sql) · PostgreSQL/Supabase schema: [`db/schema.postgres.sql`](../db/schema.postgres.sql)

```text
tickets (1) ──── (1) ticket_frt
   │
   └── (1) ──── (many) ticket_tags (ticket_id, tag_type, tag) ──── tag_catalog.tag
```

## `tickets` — raw Kaggle data (unmodified values)

| Column | Type | Nullable | Notes |
| --- | --- | --- | --- |
| `ticket_id` | TEXT PK | no | e.g. `TCKT_000001` |
| `created_at` | TEXT (ISO-8601) | no | `YYYY-MM-DDTHH:MM:SS`, UTC; range 2022-01-01 → 2025-12-30 |
| `customer_id` | TEXT | no | Synthetic customer ID |
| `customer_segment` | TEXT | no | individual, small_business, enterprise, education, non_profit |
| `channel` | TEXT | no | email, chat, phone_transcript, web_form, in_app |
| `product_area` | TEXT | no | api_integration, analytics_dashboard, mobile_app, login_auth, billing, data_export, notifications |
| `issue_type` | TEXT | no | bug, performance, security_concern, account_access, billing_problem, feature_request, how_to, other |
| `priority` | TEXT | no | urgent, high, medium, low |
| `status` | TEXT | no | resolved, closed_no_action, open, in_progress, on_hold |
| `sla_plan` | TEXT | no | platinum, gold, standard |
| `initial_message` | TEXT | no | Customer's templated issue description |
| `agent_first_reply` | TEXT | no | Templated first reply text (no timestamp in raw data) |
| `resolution_summary` | TEXT | yes | Blank for unresolved tickets → NULL |
| `resolution_time_hours` | REAL | yes | Null for open/in_progress/on_hold (39,887 rows) |
| `reopened` | INTEGER 0/1 | no | Ticket reopened |
| `customer_sentiment` | TEXT | no | very_negative, negative, neutral, positive, very_positive |
| `csat_score` | INTEGER 0–5 | no | **0 = not rated** (29,941 rows); 1–5 = rating |
| `has_attachment` | INTEGER 0/1 | no | Attachment present |
| `platform` | TEXT | no | web, ios, android, desktop_app, api_client |
| `region` | TEXT | yes | NA, EU, APAC, LATAM, MEA; 19,997 rows NULL |

## `ticket_frt` — derived (modeled FRT)

| Column | Type | Notes |
| --- | --- | --- |
| `ticket_id` | TEXT PK → tickets | One row per ticket |
| `first_response_at` | TEXT ISO-8601 | `created_at + first_response_minutes` |
| `first_response_minutes` | INTEGER | Deterministic seeded log-normal model by priority × SLA plan (see [`methodology.md`](methodology.md)) |
| `frt_target_minutes` | INTEGER | Priority SLA target: urgent 30, high 120, medium 480, low 1440 |
| `frt_sla_met` | INTEGER 0/1 | 1 when `first_response_minutes <= frt_target_minutes` |
| `derivation_method` | TEXT | `seeded-lognormal-by-priority-and-sla-plan-v1` |

> ⚠️ **Not measured from raw data.** The Kaggle CSV has no reply timestamp. Replace `first_response_at` with real first-agent-reply timestamps to productionize; all queries keep working.

## `ticket_tags` — derived normalized tags

| Column | Type | Notes |
| --- | --- | --- |
| `ticket_id` | TEXT → tickets | |
| `tag_type` | TEXT | `symptom` (exactly one per ticket) or `component` (exactly one per ticket) |
| `tag` | TEXT | See catalog below |

**Symptom tag rules** (from `issue_type` + `initial_message`, case-insensitive substring match):

| `issue_type` | Message pattern | `tag` | Label | All-time count |
| --- | --- | --- | --- | ---: |
| `bug` | "not saving" | `data-not-saving` | Data not saving | 4,186 |
| `bug` | "error message" | `error-on-click` | Error on click | 4,158 |
| `bug` | "crashing" | `app-crash` | App / page crash | 4,005 |
| `performance` | "timing out" | `query-timeout` | Query timeout | ~4,250 |
| `performance` | "very slow" | `slow-page-load` | Slow page load | ~4,230 |
| `performance` | "degraded" | `performance-degradation` | Performance degradation | ~4,120 |
| `security_concern` | "vulnerability" | `security-vulnerability` | Security vulnerability | ~4,230 |
| `security_concern` | "suspicious login" | `suspicious-login` | Suspicious login | ~4,100 |
| `security_concern` | "encryption" | `encryption-compliance` | Encryption / compliance question | ~4,200 |
| `account_access` | "2fa" | `2fa-failure` | 2FA failure | ~4,255 |
| `account_access` | "locked" | `account-lockout` | Account lockout | ~4,200 |
| `account_access` | "password is incorrect" | `password-incorrect` | Password rejected | ~4,154 |
| `billing_problem` | "charged twice" | `duplicate-charge` | Duplicate charge | ~4,066 |
| `billing_problem` | "invoice" | `invoice-error` | Invoice error | ~4,053 |
| `billing_problem` | "downgraded" | `plan-billing-mismatch` | Plan / billing mismatch | ~4,263 |
| `feature_request` | "customize" | `feature-customization-request` | Customization request | ~4,300 |
| `feature_request` | "advanced options" | `feature-advanced-options-request` | Advanced options request | ~4,200 |
| `feature_request` | "support in your product" | `feature-new-integration-request` | New integration request | ~4,000 |
| `how_to` | "setting up" | `how-to-setup` | How-to: setup | ~4,250 |
| `how_to` | "export my data" | `how-to-export` | How-to: export | ~4,250 |
| `how_to` | "configure" | `how-to-configure` | How-to: configure | ~4,250 |
| `other` | "workspace" | `general-workspace-check` | Workspace check | ~4,279 |
| `other` | "general question" | `general-account-question` | General account question | ~4,152 |
| `other` | "not sure which category" | `uncategorized-inquiry` | Uncategorized inquiry | ~4,032 |

Exact counts live in `tag_catalog` / `ticket_tags`; the loader fails if any message matches no rule.

**Component tags** (from `product_area`):
`analytics-dashboard`, `api-integration`, `billing`, `data-export`, `login-auth`, `mobile-app`, `notifications`.

## `tag_catalog`

| Column | Description |
| --- | --- |
| `tag` | Tag value used in `ticket_tags.tag` |
| `tag_type` | `symptom` or `component` |
| `label` | Human-readable label for dashboards |
| `description` | Short definition |

## View: `v_ticket_metrics`

Joins `tickets` + `ticket_frt` and adds BI-ready derived columns:

| Column | Definition |
| --- | --- |
| `month` | `substr(created_at, 1, 7)` (`YYYY-MM`) |
| `csat_rating` | `NULLIF(csat_score, 0)` |
| `is_resolved` | 1 when `status = 'resolved'` |
| `is_backlog` | 1 when `status IN ('open','in_progress','on_hold')` |
| `is_high_urgent` | 1 when `priority IN ('high','urgent')` |
| `is_satisfied` | 1 when `csat_score >= 4`; 0 when 1–3; NULL when unrated |
| `is_detractor` | 1 when `csat_score` is 1–2; 0 when ≥ 3; NULL when unrated |
| `first_response_at`, `first_response_minutes`, `frt_target_minutes`, `frt_sla_met` | From `ticket_frt` |
| `frt_minutes_from_timestamps` | Recomputed FRT from timestamps (integrity check) |

## Query output schemas

| File | Grain | Key columns |
| --- | --- | --- |
| `results/01_first_response_time.csv` | scope_type × scope | tickets, avg/median/P90 FRT, SLA attainment/breach % |
| `results/02_csat_by_category.csv` | dimension_type × category | tickets, rated, response rate, avg CSAT, satisfied/detractor %, avg FRT, high/urgent %, backlog %, reopen % |
| `results/03_top_recurring_bug_tags.csv` | bug tag | tickets, share, avg FRT, SLA attainment, CSAT, satisfied %, high/urgent %, backlog, reopen % |
| `results/04_monthly_bug_trend.csv` | month × bug tag | tickets, avg FRT, avg CSAT, backlog, high/urgent % |
| `results/05_monthly_kpis.csv` | month | tickets, resolved %, backlog %, avg FRT, SLA attainment/breach, CSAT, response rate, satisfied %, bug tickets, high/urgent %, reopen % |
| `results/06_engineering_priority_score.csv` | bug tag | rank, tickets, latest/prev month tickets, MoM %, CSAT, satisfied %, high/urgent %, backlog, reopen %, priority_score |
