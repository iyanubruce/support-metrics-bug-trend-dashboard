-- PostgreSQL / Supabase equivalent of queries/03_top_recurring_bug_tags.sql
WITH bug_ticket_counts AS (
    SELECT COUNT(DISTINCT tt.ticket_id) AS total_bug_tickets
    FROM ticket_tags tt
    JOIN tickets t ON t.ticket_id = tt.ticket_id
    WHERE t.ticket_category IN ('Bug / Defect', 'Performance & Reliability')
)
SELECT
    tt.tag,
    COUNT(*) AS tickets,
    ROUND(100.0 * COUNT(*) / btc.total_bug_tickets, 1) AS pct_of_bug_tickets,
    ROUND(AVG(EXTRACT(EPOCH FROM (t.first_response_at - t.ticket_created_at)) / 60.0)::numeric, 1) AS avg_frt_min,
    ROUND(AVG(t.csat_rating)::numeric, 2) AS avg_csat,
    COUNT(*) FILTER (WHERE t.ticket_status = 'Open') AS open_tickets,
    COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-09') AS sep_tickets,
    COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-10') AS oct_tickets,
    COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-11') AS nov_tickets,
    ROUND(100.0 * (
        COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-11') -
        COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-10')
    ) / NULLIF(COUNT(*) FILTER (WHERE to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') = '2026-10'), 0), 1) AS oct_to_nov_pct
FROM ticket_tags tt
JOIN tickets t ON t.ticket_id = tt.ticket_id
CROSS JOIN bug_ticket_counts btc
GROUP BY tt.tag
ORDER BY tickets DESC;
