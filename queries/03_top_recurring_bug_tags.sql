-- 03. Top recurring bug tags with quality impact and monthly trend.
-- Uses the normalized ticket_tags table (one row per ticket/tag pair), so a
-- ticket with multiple tags contributes to each tag's count.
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
    ROUND(AVG((julianday(t.first_response_at) - julianday(t.ticket_created_at)) * 1440.0), 1) AS avg_frt_min,
    ROUND(AVG(t.csat_rating), 2) AS avg_csat,
    SUM(CASE WHEN t.ticket_status = 'Open' THEN 1 ELSE 0 END) AS open_tickets,
    SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-09' THEN 1 ELSE 0 END) AS sep_tickets,
    SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-10' THEN 1 ELSE 0 END) AS oct_tickets,
    SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-11' THEN 1 ELSE 0 END) AS nov_tickets,
    ROUND(100.0 * (
        SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-11' THEN 1 ELSE 0 END) -
        SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-10' THEN 1 ELSE 0 END)
    ) / NULLIF(SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-10' THEN 1 ELSE 0 END), 0), 1) AS oct_to_nov_pct
FROM ticket_tags tt
JOIN tickets t ON t.ticket_id = tt.ticket_id
CROSS JOIN bug_ticket_counts btc
GROUP BY tt.tag
ORDER BY tickets DESC;
