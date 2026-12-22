-- PostgreSQL / Supabase equivalent of queries/01_first_response_time.sql
WITH base AS (
    SELECT ticket_id, 'Overall' AS scope_type, 'All tickets'::text AS scope,
           EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0 AS frt_min
    FROM tickets
    UNION ALL
    SELECT ticket_id, 'Category', ticket_category,
           EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0 FROM tickets
    UNION ALL
    SELECT ticket_id, 'Priority', ticket_priority,
           EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0 FROM tickets
    UNION ALL
    SELECT ticket_id, 'Month', to_char(ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM'),
           EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0 FROM tickets
)
SELECT
    scope_type,
    scope,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min)::numeric, 1) AS avg_frt_min,
    ROUND(percentile_cont(0.5) WITHIN GROUP (ORDER BY frt_min)::numeric, 1) AS median_frt_min,
    ROUND(percentile_cont(0.9) WITHIN GROUP (ORDER BY frt_min)::numeric, 1) AS p90_frt_min,
    ROUND(100.0 * COUNT(*) FILTER (WHERE frt_min > 60) / COUNT(*), 1) AS pct_over_60min_sla
FROM base
GROUP BY scope_type, scope
ORDER BY
    CASE scope_type WHEN 'Overall' THEN 0 WHEN 'Category' THEN 1
                    WHEN 'Priority' THEN 2 ELSE 3 END,
    scope;
