# Monthly Product Feedback Brief — November 2026

**To:** Product & Engineering Leadership  
**From:** Customer Support (Tier 2)  
**Re:** Top 3 recurring bugs to prioritize based on Sep–Nov 2026 ticket data  
**Data:** 500 tickets (`data/support_tickets.csv`), SQLite metrics in `results/`, dashboard in `looker_studio/dashboard-preview.html`

---

## Executive summary

November volume was steady (**174 tickets**, +2.4% vs. October), but support quality slipped: **25.3% of tickets breached the 60-minute first-response SLA** (up from 19.4% in October), and **Nov CSAT averaged 3.20** with only 42.6% of rated responses at 4–5. The drag is concentrated in two categories — **Bug / Defect** and **Performance & Reliability** — which together account for **254 of 500 tickets (50.8%)**, average **CSAT 2.52 / 2.54**, and **43.7% / 33.8% SLA breach rates**. Healthy categories (How-To 4.14, Feature Request 4.21, Billing 3.83, Account 3.74) are not the problem.

**Recommendation:** Engineering should take the three bug tags below in order. Together they represent **194 of 254 bug tickets (76.4%)** and almost all of the November SLA deterioration.

## Top 3 bugs to prioritize

| Rank | Bug tag | Tickets (% of bug tickets) | Monthly trend (Sep → Oct → Nov) | Avg FRT | Avg CSAT | Open | Priority score |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: |
| **1** | `webhook-retry-storm` | **81 (31.9%)** | 26 → 19 → **36** (**+89.5%** MoM) | 73.5 min | **2.20** | 7 | **574.7** |
| **2** | `csv-export-timeout` | **76 (29.9%)** | 22 → 33 → 21 (−36.4% MoM) | 62.5 min | 2.35 | 5 | **330.0** |
| **3** | `sso-login-loop` | **37 (14.6%)** | 8 → 15 → 14 (−6.7% MoM) | **63.5 min** | **2.42** | 1 | **197.8** |

*Priority score = `(2 × Nov tickets + 0.25 × total tickets) × (5 − avg CSAT) × (1 + avg FRT / 60)` — SQL in `queries/06_engineering_priority_score.sql`. It weights current-month volume, dissatisfaction, and response delay.*

### 1. `webhook-retry-storm` — clear regression, fastest-growing impact
- **What customers report:** after the v2.4 release, webhook endpoints receive the same event repeatedly and customer queues back up.
- **Why it's #1:** volume nearly doubled month-over-month (19 → 36), it has the worst CSAT (2.20) and slowest first response (73.5 min) of any tag, and 7 tickets remain open.
- **Ask:** confirm whether v2.4 changed retry scheduling or delivery concurrency; ship a replay-safe backoff/idempotency fix and share a repro window with Support so we can proactively contact affected accounts.

### 2. `csv-export-timeout` — high volume and low CSAT even as volume falls
- **What customers report:** exports above ~50k rows fail with a gateway timeout after about two minutes.
- **Why it's #2:** still the second-largest bug driver (76 tickets, 29.9%) with 2.35 CSAT and 5 open tickets. The −36.4% November decline suggests mitigation is helping, but customers are still blocked on large exports.
- **Ask:** finish moving large exports to an async job (queued export → email/download link) and give Support a documented workaround (date-range splitting or row limit) to publish in the help center.

### 3. `sso-login-loop` — persistent, high-effort, low satisfaction
- **What customers report:** Okta SAML users bounce between the identity provider and the login screen after identity-setting changes.
- **Why it's #3:** 37 tickets (14.6%), 2.42 CSAT, and the second-slowest FRT at 63.5 min. Volume jumped from 8 in September to 14–15 in Oct/Nov and has not returned to baseline.
- **Ask:** add a pre-save SAML configuration validator (ACS URL / audience / clock skew) and better error messaging on the redirect callback so customers can self-diagnose.

## Supporting signals

- **First Response Time:** overall avg **40.4 min**, median **32 min**, P90 **78 min**, **21.2%** over the 60-minute SLA. Bug/Defect and Performance tickets drive the tail.
- **CSAT by category (lowest first):** Bug / Defect 2.52, Performance & Reliability 2.54, Account & Access 3.74, Billing & Subscription 3.83, How-To 4.14, Feature Request 4.21.
- **Other tags to watch:** `dashboard-slow-load` (42 tickets, falling 22 → 6 in Nov) and `mobile-push-delay` (35 tickets, 16 → 7). `api-401-key-expiry` rose to 10 in Nov from 4 in Oct — likely related to key-rotation communications rather than a product bug; Support will handle with a proactive email.
- **Open tickets:** 39 tickets remain open overall (19 created in Sep, 8 in Oct, 12 in Nov); 7 of them are tagged `webhook-retry-storm`, the largest open-tag backlog.

## What Support will do

1. Publish a status/known-issue note for webhook retries and a self-serve CSV export workaround.
2. Proactively contact accounts with open tickets on the top 3 tags within one business day of this brief.
3. Add a weekly tag-trend check to the support dashboard and flag any tag growing >30% week-over-week.

## Next check-in

Review the first two weeks of December data on **January 6, 2027** to confirm whether `webhook-retry-storm` volume and November's 25.3% SLA breach rate are trending down.

---

*Dataset note: synthetic 500-ticket sample modeled on the CC0 Kaggle Customer Support Ticket Dataset schema (Sep 1 – Nov 30, 2026). All figures are reproducible via `python3 scripts/generate_dataset.py && python3 scripts/load_sqlite.py && python3 scripts/run_queries.py`.*
