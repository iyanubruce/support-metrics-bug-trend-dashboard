-- 05 (PostgreSQL / Supabase). Monthly headline KPIs.
SELECT
    month,
    COUNT(*) AS tickets,
    ROUND(100.0 * AVG(is_resolved)::numeric, 1) AS pct_resolved,
    ROUND(100.0 * AVG(is_backlog)::numeric, 1) AS pct_backlog,
    ROUND(AVG(first_response_minutes)::numeric, 1) AS avg_frt_min,
    ROUND(100.0 * AVG(frt_sla_met)::numeric, 1) AS frt_sla_attainment_pct,
    ROUND(100.0 * (1.0 - AVG(frt_sla_met)::numeric), 1) AS frt_sla_breach_pct,
    ROUND(AVG(csat_rating)::numeric, 2) AS avg_csat,
    ROUND(100.0 * COUNT(csat_rating) / COUNT(*), 1) AS csat_response_rate_pct,
    ROUND(100.0 * AVG(is_satisfied)::numeric, 1) AS pct_satisfied_4_5,
    SUM(CASE WHEN issue_type = 'bug' THEN 1 ELSE 0 END) AS bug_tickets,
    ROUND(100.0 * AVG(is_high_urgent)::numeric, 1) AS pct_high_urgent,
    ROUND(100.0 * AVG(reopened)::numeric, 1) AS pct_reopened
FROM v_ticket_metrics
GROUP BY month
ORDER BY month;
