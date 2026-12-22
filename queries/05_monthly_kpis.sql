-- 05. Monthly headline KPIs (for Looker Studio scorecards and trend line).
-- FRT is rounded to 2 decimals before the SLA comparison because SQLite's
-- julianday() uses floating point and can report exactly-60-minute tickets as
-- 60.0000000001, which would falsely count as a breach.
WITH base AS (
    SELECT
        substr(ticket_created_at, 1, 7) AS month,
        csat_rating,
        ticket_status,
        ROUND((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0, 2) AS frt_min
    FROM tickets
)
SELECT
    month,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min), 1) AS avg_frt_min,
    ROUND(100.0 * SUM(CASE WHEN frt_min > 60 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_frt_sla_breach,
    ROUND(AVG(csat_rating), 2) AS avg_csat,
    ROUND(100.0 * SUM(CASE WHEN csat_rating >= 4 THEN 1 ELSE 0 END) / COUNT(csat_rating), 1) AS pct_satisfied_4_5,
    SUM(CASE WHEN ticket_status = 'Open' THEN 1 ELSE 0 END) AS open_tickets
FROM base
GROUP BY month
ORDER BY month;
