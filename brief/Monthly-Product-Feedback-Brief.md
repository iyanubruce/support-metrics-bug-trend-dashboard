# Monthly Product Feedback Brief — December 2025

**To:** Product & Engineering Leadership  
**From:** Customer Support (Tier 2)  
**Re:** Top 3 recurring bugs to prioritize based on December 2025 and full-year ticket data  
**Data:** 100,000 tickets (`data/raw/synthetic-it-support-tickets.zip`, Jan 2022 – Dec 2025); SQL in `queries/`, outputs in `results/`, dashboard in `looker_studio/dashboard-preview.html`

---

## Executive summary

December volume was steady — **2,129 tickets** (+0.7% vs. November) — and support quality held: **FRT SLA attainment 93.2%** (+0.3 pp), average first response **275 min** (−24 min), **CSAT 3.23** (+0.05), and backlog **39.5%** (−0.9 pp). Bug-category tickets rose slightly to **273** (12.8% of December volume, +13 vs. November) out of **3,146 bug tickets in 2025** and **12,349 across the full 2022–2025 dataset**.

The structural drag is concentrated in four severe issue types: **security_concern (CSAT 2.80), account_access (2.81), performance (2.82), and billing_problem (2.83)**. Only ~27–28% of their rated responses are satisfied (4–5), versus **~60%** for how_to (3.74) and feature_request (3.72). Those four categories cover 49,962 tickets (50.0% of all volume).

**Recommendation:** Engineering should take the three bug clusters below in order. They account for **12,349 of 12,349 bug tickets (100%)** — every bug ticket maps to one of the three symptom tags — and together represent **273 of December's bug tickets (100%)**.

## Top 3 bugs to prioritize

| Rank | Bug tag | Tickets (% of bug tickets) | Dec vs Nov 2025 | Avg FRT | Avg CSAT | Backlog | Reopen | BPI |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| **1** | `data-not-saving` | **4,186 (33.9%)** | 90 → **97** (+7.8%) | 289 min | 3.43 | 1,686 (40.3%) | 5.0% | **58.7** |
| **2** | `error-on-click` | **4,158 (33.7%)** | 90 → **93** (+3.3%) | 283 min | 3.42 | 1,653 (39.8%) | **5.3%** | **58.6** |
| **3** | `app-crash` | **4,005 (32.4%)** | 80 → **83** (+3.8%) | **295 min** | 3.43 | 1,582 (39.5%) | 4.8% | **56.4** |

*BPI (Bug Priority Index, 0–100) = 40% relative volume + 20% high/urgent share + 20% backlog share + 10% reopen rate + 10% dissatisfaction (1 − % satisfied CSAT 4–5). SQL: [`queries/06_engineering_priority_score.sql`](../queries/06_engineering_priority_score.sql).*

### 1. `data-not-saving` — largest and fastest-growing bug cluster
- **What customers report:** “The {product area} feature is not saving my changes.”
- **Why it's #1:** most frequent bug tag (4,186 tickets, 33.9%), largest open backlog (1,686; 40.3%), and December volume rose 7.8% month-over-month while every other tag grew <4%. Most affected areas: **billing (647)**, **data-export (627)**, **mobile-app (608)**, **api-integration (602)**. CSAT 3.43; 48.8% satisfied.
- **Ask:** add client-side dirty-state detection with autosave/retry and an explicit “saved” confirmation; audit persistence failures on billing and data-export first. Support will publish a “save before navigating” workaround and a known-issue note.

### 2. `error-on-click` — highest severity and reopen rate
- **What customers report:** an error message appears when clicking a section/module.
- **Why it's #2:** 4,158 tickets (33.7%), the **highest high/urgent share (26.3%)** and **highest reopen rate (5.3%)** of the three tags, with 1,653 backlog tickets (39.8%). Most affected areas: **notifications (613)**, **billing (612)**, **mobile-app (601)**, **login-auth (601)**.
- **Ask:** replace generic error toasts with an actionable error code, a retry action, and a help-center link; add error-boundary telemetry keyed by product area/section so Support can separate one bug from seven symptoms.

### 3. `app-crash` — slowest response, broad surface area
- **What customers report:** the page/app keeps crashing whenever a section is opened.
- **Why it's #3:** 4,005 tickets (32.4%), **slowest average first response (295 min)**, 1,582 backlog tickets (39.5%), CSAT 3.43. Most affected areas: **notifications (615)**, **data-export (592)**, **analytics-dashboard (585)**, **api-integration (574)**.
- **Ask:** ship crash-free-session telemetry by product area and release; prioritize crash traces in notifications and data-export; add a safe-mode fallback so a crashed section does not block the rest of the workspace.

## Supporting signals

- **First Response Time (modeled*):** overall avg **289 min (4.8h)**, median **188 min**, P90 **656 min**; **FRT SLA attainment 93.6%** (breach 6.4%). Weak spot is the shortest target: **urgent attainment 80.8%** (19.2% breach; target 30 min) and high 89.3% (target 2h) vs. medium 94.5% and low 96.7%. By plan: standard 92.6%, gold 94.7%, platinum 97.0%.
- **CSAT by issue type (rated responses, 70.1% response rate):** security_concern **2.80**, account_access **2.81**, performance **2.82**, billing_problem **2.83**, bug **3.43**, other **3.44**, feature_request **3.72**, how_to **3.74** (overall 3.20; 41.3% satisfied, 29.5% detractors).
- **CSAT by product area:** tight band **3.16–3.23** (`analytics_dashboard` lowest at 3.16; `mobile_app` highest at 3.23) — issue type is the sharper lens than surface area.
- **Backlog & resolution:** 39,887 tickets (39.9%) are open/in-progress/on-hold; **10,027 are high/urgent**. Median resolution time (resolved tickets): urgent **4.9h**, high **14.7h**, medium **29.8h**, low **45.5h**.
- **Reopens:** ~5% overall, essentially flat across issue types (4.8%–5.3%) — not a differentiator except as a tiebreaker for `error-on-click`.

## What Support will do

1. Publish known-issue notes for the top 3 bug tags with workarounds and a feedback thread.
2. Proactively contact accounts with open high/urgent tickets (10,027 tickets) and open tickets tagged with the top 3 bugs.
3. Run a weekly BPI + tag-trend review; flag any tag growing >20% week-over-week or any urgent FRT attainment drop below 80%.
4. Add product-area breakdowns to the weekly support stand-up so engineering gets reproduction context with every escalation.

## Next check-in

Review the first two weeks of January 2026 data on **January 15, 2026** to confirm whether `data-not-saving` volume and the 80.8% urgent FRT attainment are improving.

---

*\*Method & dataset notes: Synthetic IT support tickets from Kaggle (`ahsanneural/synthetic-it-support-tickets`, CC BY 4.0; 100,000 rows, 2022-01-01 → 2025-12-30). Because the raw CSV contains no reply timestamp, FRT is **modeled** with a documented seeded log-normal model by priority and SLA plan (`docs/methodology.md`). Bug tags are derived from `issue_type = 'bug'` + `initial_message` keywords. The source is synthetic and near-uniform across product areas, so tag differences are small (BPI 58.7 vs 58.6 vs 56.4) — treat this brief as a demonstration of the reporting workflow; validate the same queries against production helpdesk data before making roadmap commitments. Raw `csat_score = 0` means “not rated” (29.9% of rows) and is excluded from CSAT averages.*
