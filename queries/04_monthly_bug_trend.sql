-- 04. Monthly bug-tag trend (for stacked bar / line chart in Looker Studio).
SELECT
    substr(t.ticket_created_at, 1, 7) AS month,
    tt.tag,
    COUNT(*) AS tickets,
    ROUND(AVG((julianday(t.first_response_at) - julianday(t.ticket_created_at)) * 1440.0), 1) AS avg_frt_min,
    ROUND(AVG(t.csat_rating), 2) AS avg_csat
FROM ticket_tags tt
JOIN tickets t ON t.ticket_id = tt.ticket_id
GROUP BY month, tt.tag
ORDER BY month, tickets DESC;
