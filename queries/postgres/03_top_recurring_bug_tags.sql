-- 03 (PostgreSQL / Supabase). Top recurring bug tags for issue_type = 'bug'.
WITH bug_base AS (
    SELECT * FROM v_ticket_metrics WHERE issue_type = 'bug'
),
tagged AS (
    SELECT tt.tag, b.*
    FROM bug_base b
    JOIN ticket_tags tt ON tt.ticket_id = b.ticket_id AND tt.tag_type = 'symptom'
),
totals AS (
    SELECT COUNT(*) AS total_bug_tickets FROM bug_base
)
SELECT
    g.tag,
    COUNT(*) AS tickets,
    ROUND(100.0 * COUNT(*) / t.total_bug_tickets, 1) AS pct_of_bug_tickets,
    ROUND(AVG(g.first_response_minutes)::numeric, 1) AS avg_frt_min,
    ROUND(100.0 * AVG(g.frt_sla_met)::numeric, 1) AS frt_sla_attainment_pct,
    ROUND(AVG(g.csat_rating)::numeric, 2) AS avg_csat,
    ROUND(100.0 * AVG(g.is_satisfied)::numeric, 1) AS pct_satisfied_4_5,
    ROUND(100.0 * AVG(g.is_high_urgent)::numeric, 1) AS pct_high_urgent,
    SUM(g.is_backlog) AS backlog_tickets,
    ROUND(100.0 * AVG(g.is_backlog)::numeric, 1) AS pct_backlog,
    ROUND(100.0 * AVG(g.reopened)::numeric, 1) AS pct_reopened
FROM tagged g
CROSS JOIN totals t
GROUP BY g.tag
ORDER BY tickets DESC;
