-- 02. Customer Satisfaction (CSAT, 1-5) by issue type and product area.
-- Raw csat_score uses 0 for "not rated"; v_ticket_metrics exposes csat_rating as NULL
-- for those rows so averages never dilute with zeros. Unrated tickets stay in ticket
-- counts and drive csat_response_rate_pct.
WITH base AS (
    SELECT 'Issue type' AS dimension_type, issue_type AS category,
           csat_rating, is_satisfied, is_detractor, first_response_minutes,
           is_high_urgent, is_backlog, reopened
    FROM v_ticket_metrics
    UNION ALL
    SELECT 'Product area', product_area,
           csat_rating, is_satisfied, is_detractor, first_response_minutes,
           is_high_urgent, is_backlog, reopened
    FROM v_ticket_metrics
)
SELECT
    dimension_type,
    category,
    COUNT(*) AS tickets,
    COUNT(csat_rating) AS rated_tickets,
    ROUND(100.0 * COUNT(csat_rating) / COUNT(*), 1) AS csat_response_rate_pct,
    ROUND(AVG(csat_rating), 2) AS avg_csat,
    ROUND(100.0 * AVG(is_satisfied), 1) AS pct_satisfied_4_5,
    ROUND(100.0 * AVG(is_detractor), 1) AS pct_detractor_1_2,
    ROUND(AVG(first_response_minutes), 1) AS avg_frt_min,
    ROUND(100.0 * AVG(is_high_urgent), 1) AS pct_high_urgent,
    ROUND(100.0 * AVG(is_backlog), 1) AS pct_backlog,
    ROUND(100.0 * AVG(reopened), 1) AS pct_reopened
FROM base
GROUP BY dimension_type, category
ORDER BY dimension_type, avg_csat ASC;
