-- PostgreSQL / Supabase equivalent of queries/04_monthly_bug_trend.sql
SELECT
    to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month,
    tt.tag,
    COUNT(*) AS tickets,
    ROUND(AVG(EXTRACT(EPOCH FROM (t.first_response_at - t.ticket_created_at)) / 60.0)::numeric, 1) AS avg_frt_min,
    ROUND(AVG(t.csat_rating)::numeric, 2) AS avg_csat
FROM ticket_tags tt
JOIN tickets t ON t.ticket_id = tt.ticket_id
GROUP BY month, tt.tag
ORDER BY month, tickets DESC;
