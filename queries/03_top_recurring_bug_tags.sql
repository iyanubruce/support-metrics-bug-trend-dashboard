-- 03. Top recurring bug tags (issue_type = 'bug') with quality and backlog impact.
-- "Bug tags" are symptom tags derived from the customer's initial message:
--   not saving -> data-not-saving, crashing -> app-crash, error message -> error-on-click.
-- ticket_tags is normalized (one row per ticket/tag), so joins stay simple and accurate.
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
    ROUND(AVG(g.first_response_minutes), 1) AS avg_frt_min,
    ROUND(100.0 * AVG(g.frt_sla_met), 1) AS frt_sla_attainment_pct,
    ROUND(AVG(g.csat_rating), 2) AS avg_csat,
    ROUND(100.0 * AVG(g.is_satisfied), 1) AS pct_satisfied_4_5,
    ROUND(100.0 * AVG(g.is_high_urgent), 1) AS pct_high_urgent,
    SUM(g.is_backlog) AS backlog_tickets,
    ROUND(100.0 * AVG(g.is_backlog), 1) AS pct_backlog,
    ROUND(100.0 * AVG(g.reopened), 1) AS pct_reopened
FROM tagged g
CROSS JOIN totals t
GROUP BY g.tag
ORDER BY tickets DESC;
