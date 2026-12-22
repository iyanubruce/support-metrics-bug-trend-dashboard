-- 06. Transparent Bug Priority Index (BPI, 0-100) for the Monthly Product Feedback Brief.
-- Weights:
--   40% relative volume (tag tickets / largest tag volume)
--   20% high/urgent share
--   20% backlog share (open + in_progress + on_hold)
--   10% reopen rate
--   10% dissatisfaction (1 - % satisfied CSAT 4-5)
-- Also shows the latest month vs previous month trend (latest month in dataset).
WITH bounds AS (
    SELECT
        MAX(month) AS latest_month,
        strftime('%Y-%m', date(MAX(month) || '-01', '-1 month')) AS prev_month
    FROM v_ticket_metrics
),
bug_base AS (
    SELECT * FROM v_ticket_metrics WHERE issue_type = 'bug'
),
tagged AS (
    SELECT tt.tag, b.*
    FROM bug_base b
    JOIN ticket_tags tt ON tt.ticket_id = b.ticket_id AND tt.tag_type = 'symptom'
),
totals AS (
    SELECT COUNT(*) AS total_bug_tickets FROM bug_base
),
per_tag AS (
    SELECT
        g.tag,
        COUNT(*) AS tickets,
        ROUND(100.0 * COUNT(*) / t.total_bug_tickets, 1) AS pct_of_bug_tickets,
        SUM(CASE WHEN g.month = (SELECT latest_month FROM bounds) THEN 1 ELSE 0 END) AS latest_month_tickets,
        SUM(CASE WHEN g.month = (SELECT prev_month FROM bounds) THEN 1 ELSE 0 END) AS prev_month_tickets,
        ROUND(100.0 * (
            SUM(CASE WHEN g.month = (SELECT latest_month FROM bounds) THEN 1 ELSE 0 END) -
            SUM(CASE WHEN g.month = (SELECT prev_month FROM bounds) THEN 1 ELSE 0 END)
        ) / NULLIF(SUM(CASE WHEN g.month = (SELECT prev_month FROM bounds) THEN 1 ELSE 0 END), 0), 1) AS latest_mom_pct,
        ROUND(AVG(g.first_response_minutes), 1) AS avg_frt_min,
        ROUND(AVG(g.csat_rating), 2) AS avg_csat,
        ROUND(100.0 * AVG(g.is_satisfied), 1) AS pct_satisfied_4_5,
        ROUND(100.0 * AVG(g.is_high_urgent), 1) AS pct_high_urgent,
        SUM(g.is_backlog) AS backlog_tickets,
        ROUND(100.0 * AVG(g.is_backlog), 1) AS pct_backlog,
        ROUND(100.0 * AVG(g.reopened), 1) AS pct_reopened
    FROM tagged g
    CROSS JOIN totals t
    GROUP BY g.tag
),
scored AS (
    SELECT
        *,
        ROUND(100.0 * (
            0.40 * (tickets * 1.0 / MAX(tickets) OVER ())
            + 0.20 * (pct_high_urgent / 100.0)
            + 0.20 * (pct_backlog / 100.0)
            + 0.10 * (pct_reopened / 100.0)
            + 0.10 * (1.0 - pct_satisfied_4_5 / 100.0)
        ), 1) AS priority_score
    FROM per_tag
)
SELECT
    ROW_NUMBER() OVER (ORDER BY priority_score DESC, tickets DESC) AS rank,
    tag,
    tickets,
    pct_of_bug_tickets,
    latest_month_tickets,
    prev_month_tickets,
    latest_mom_pct,
    avg_frt_min,
    avg_csat,
    pct_satisfied_4_5,
    pct_high_urgent,
    backlog_tickets,
    pct_backlog,
    pct_reopened,
    priority_score
FROM scored
ORDER BY priority_score DESC, tickets DESC;
