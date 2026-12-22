-- 01. First Response Time (FRT) in minutes, computed from raw timestamps.
-- Scope: Overall, by category, by priority, and by month.
-- SLA benchmark used here: 60 minutes (adjust to your team's target).
WITH base AS (
    SELECT ticket_id, 'Overall' AS scope_type, 'All tickets' AS scope,
           ROUND((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0, 2) AS frt_min
    FROM tickets
    UNION ALL
    SELECT ticket_id, 'Category', ticket_category,
           ROUND((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0, 2)
    FROM tickets
    UNION ALL
    SELECT ticket_id, 'Priority', ticket_priority,
           ROUND((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0, 2)
    FROM tickets
    UNION ALL
    SELECT ticket_id, 'Month', substr(ticket_created_at, 1, 7),
           ROUND((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0, 2)
    FROM tickets
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY scope_type, scope ORDER BY frt_min) AS rn,
           COUNT(*)    OVER (PARTITION BY scope_type, scope) AS n
    FROM base
)
SELECT
    scope_type,
    scope,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min), 1) AS avg_frt_min,
    ROUND(MAX(CASE WHEN rn = (n + 1) / 2 THEN frt_min END), 1) AS median_frt_min,
    ROUND(MAX(CASE WHEN rn = CAST(ROUND(0.9 * n) AS INTEGER) THEN frt_min END), 1) AS p90_frt_min,
    ROUND(100.0 * SUM(CASE WHEN frt_min > 60 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_over_60min_sla
FROM ranked
GROUP BY scope_type, scope
ORDER BY
    CASE scope_type WHEN 'Overall' THEN 0 WHEN 'Category' THEN 1
                    WHEN 'Priority' THEN 2 ELSE 3 END,
    scope;
