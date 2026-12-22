-- PostgreSQL / Supabase equivalent of queries/06_engineering_priority_score.sql
WITH per_tag AS (
    SELECT
        tt.tag,
        COUNT(*) AS tickets,
        ROUND(AVG(t.csat_rating)::numeric, 2) AS avg_csat,
        ROUND(AVG(EXTRACT(EPOCH FROM (t.first_response_at - t.ticket_created_at)) / 60.0)::numeric, 1) AS avg_frt_min,
        COUNT(*) FILTER (WHERE t.ticket_status = 'Open') AS open_tickets,
        COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-10') AS oct_tickets,
        COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-11') AS nov_tickets
    FROM ticket_tags tt
    JOIN tickets t ON t.ticket_id = tt.ticket_id
    GROUP BY tt.tag
)
SELECT
    tag,
    tickets,
    nov_tickets,
    oct_tickets,
    open_tickets,
    avg_csat,
    avg_frt_min,
    ROUND((2.0 * nov_tickets + 0.25 * tickets) * (5.0 - avg_csat) * (1.0 + avg_frt_min / 60.0), 1) AS priority_score
FROM per_tag
ORDER BY priority_score DESC;
