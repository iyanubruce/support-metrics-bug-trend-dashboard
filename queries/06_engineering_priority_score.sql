-- 06. Transparent engineering priority score for the Monthly Product Feedback Brief.
-- Formula (documented in brief/Monthly-Product-Feedback-Brief.md):
--   score = (2 * nov_tickets + 0.25 * total_tickets)
--           * (5 - avg_csat) * (1 + avg_frt_min / 60)
-- Rewards current-month volume, customer dissatisfaction, and slow first
-- response; penalizes tags that are already trending down.
WITH per_tag AS (
    SELECT
        tt.tag,
        COUNT(*) AS tickets,
        ROUND(AVG(t.csat_rating), 2) AS avg_csat,
        ROUND(AVG((julianday(t.first_response_at) - julianday(t.ticket_created_at)) * 1440.0), 1) AS avg_frt_min,
        SUM(CASE WHEN t.ticket_status = 'Open' THEN 1 ELSE 0 END) AS open_tickets,
        SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-10' THEN 1 ELSE 0 END) AS oct_tickets,
        SUM(CASE WHEN substr(t.ticket_created_at, 1, 7) = '2026-11' THEN 1 ELSE 0 END) AS nov_tickets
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
