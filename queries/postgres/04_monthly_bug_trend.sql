-- 04 (PostgreSQL / Supabase). Monthly bug-tag trend.
SELECT
    v.month,
    tt.tag,
    COUNT(*) AS tickets,
    ROUND(AVG(v.first_response_minutes)::numeric, 1) AS avg_frt_min,
    ROUND(AVG(v.csat_rating)::numeric, 2) AS avg_csat,
    SUM(v.is_backlog) AS backlog_tickets,
    ROUND(100.0 * AVG(v.is_high_urgent)::numeric, 1) AS pct_high_urgent
FROM v_ticket_metrics v
JOIN ticket_tags tt ON tt.ticket_id = v.ticket_id AND tt.tag_type = 'symptom'
WHERE v.issue_type = 'bug'
GROUP BY v.month, tt.tag
ORDER BY v.month, tickets DESC;
