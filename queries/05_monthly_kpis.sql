-- 05. Monthly headline KPIs across the full dataset (Jan 2022 - Dec 2025).
-- Used for scorecards and monthly trend lines in the dashboard.
-- Notes: csat_rating is NULL when csat_score = 0 (not rated), so CSAT averages
-- exclude unrated tickets; is_backlog = status in (open, in_progress, on_hold).
SELECT
    month,
    COUNT(*) AS tickets,
    ROUND(100.0 * AVG(is_resolved), 1) AS pct_resolved,
    ROUND(100.0 * AVG(is_backlog), 1) AS pct_backlog,
    ROUND(AVG(first_response_minutes), 1) AS avg_frt_min,
    ROUND(100.0 * AVG(frt_sla_met), 1) AS frt_sla_attainment_pct,
    ROUND(100.0 * (1.0 - AVG(frt_sla_met)), 1) AS frt_sla_breach_pct,
    ROUND(AVG(csat_rating), 2) AS avg_csat,
    ROUND(100.0 * COUNT(csat_rating) / COUNT(*), 1) AS csat_response_rate_pct,
    ROUND(100.0 * AVG(is_satisfied), 1) AS pct_satisfied_4_5,
    SUM(CASE WHEN issue_type = 'bug' THEN 1 ELSE 0 END) AS bug_tickets,
    ROUND(100.0 * AVG(is_high_urgent), 1) AS pct_high_urgent,
    ROUND(100.0 * AVG(reopened), 1) AS pct_reopened
FROM v_ticket_metrics
GROUP BY month
ORDER BY month;
