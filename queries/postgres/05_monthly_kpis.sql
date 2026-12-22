-- PostgreSQL / Supabase equivalent of queries/05_monthly_kpis.sql
WITH base AS (
    SELECT
        to_char(ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month,
        csat_rating,
        ticket_status,
        EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0 AS frt_min
    FROM tickets
)
SELECT
    month,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min)::numeric, 1) AS avg_frt_min,
    ROUND(100.0 * COUNT(*) FILTER (WHERE frt_min > 60) / COUNT(*), 1) AS pct_frt_sla_breach,
    ROUND(AVG(csat_rating)::numeric, 2) AS avg_csat,
    ROUND(100.0 * COUNT(*) FILTER (WHERE csat_rating >= 4) / COUNT(csat_rating), 1) AS pct_satisfied_4_5,
    COUNT(*) FILTER (WHERE ticket_status = 'Open') AS open_tickets
FROM base
GROUP BY month
ORDER BY month;
