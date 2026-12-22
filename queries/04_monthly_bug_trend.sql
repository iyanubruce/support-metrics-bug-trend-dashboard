-- 04. Monthly bug-tag trend (stacked bar / line chart in Looker Studio).
-- Bug tickets only (issue_type = 'bug'), one row per month x symptom tag.
SELECT
    substr(v.created_at, 1, 7) AS month,
    tt.tag,
    COUNT(*) AS tickets,
    ROUND(AVG(v.first_response_minutes), 1) AS avg_frt_min,
    ROUND(AVG(v.csat_rating), 2) AS avg_csat,
    SUM(v.is_backlog) AS backlog_tickets,
    ROUND(100.0 * AVG(v.is_high_urgent), 1) AS pct_high_urgent
FROM v_ticket_metrics v
JOIN ticket_tags tt ON tt.ticket_id = v.ticket_id AND tt.tag_type = 'symptom'
WHERE v.issue_type = 'bug'
GROUP BY month, tt.tag
ORDER BY month, tickets DESC;
