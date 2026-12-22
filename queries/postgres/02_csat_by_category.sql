-- 02 (PostgreSQL / Supabase). CSAT by issue type and product area.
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
    ROUND(AVG(csat_rating)::numeric, 2) AS avg_csat,
    ROUND(100.0 * AVG(is_satisfied)::numeric, 1) AS pct_satisfied_4_5,
    ROUND(100.0 * AVG(is_detractor)::numeric, 1) AS pct_detractor_1_2,
    ROUND(AVG(first_response_minutes)::numeric, 1) AS avg_frt_min,
    ROUND(100.0 * AVG(is_high_urgent)::numeric, 1) AS pct_high_urgent,
    ROUND(100.0 * AVG(is_backlog)::numeric, 1) AS pct_backlog,
    ROUND(100.0 * AVG(reopened)::numeric, 1) AS pct_reopened
FROM base
GROUP BY dimension_type, category
ORDER BY dimension_type, avg_csat ASC;
