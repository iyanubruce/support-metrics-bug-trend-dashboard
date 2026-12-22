-- 01 (PostgreSQL / Supabase). First Response Time by scope.
-- Uses percentile_cont for exact median / P90. FRT is the modeled ticket_frt field
-- (see docs/methodology.md); swap in real reply timestamps when available.
WITH base AS (
    SELECT ticket_id, 'Overall' AS scope_type, 'All tickets' AS scope,
           first_response_minutes AS frt_min, frt_sla_met
    FROM v_ticket_metrics
    UNION ALL
    SELECT ticket_id, 'Issue type', issue_type, first_response_minutes, frt_sla_met
    FROM v_ticket_metrics
    UNION ALL
    SELECT ticket_id, 'Priority', priority, first_response_minutes, frt_sla_met
    FROM v_ticket_metrics
    UNION ALL
    SELECT ticket_id, 'SLA plan', sla_plan, first_response_minutes, frt_sla_met
    FROM v_ticket_metrics
)
SELECT
    scope_type,
    scope,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min)::numeric, 1) AS avg_frt_min,
    ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY frt_min))::numeric, 1) AS median_frt_min,
    ROUND((percentile_cont(0.9) WITHIN GROUP (ORDER BY frt_min))::numeric, 1) AS p90_frt_min,
    ROUND(100.0 * AVG(frt_sla_met)::numeric, 1) AS frt_sla_attainment_pct,
    ROUND(100.0 * (1.0 - AVG(frt_sla_met)::numeric), 1) AS frt_sla_breach_pct
FROM base
GROUP BY scope_type, scope
ORDER BY
    CASE scope_type WHEN 'Overall' THEN 0 WHEN 'Issue type' THEN 1
                    WHEN 'Priority' THEN 2 ELSE 3 END,
    CASE scope_type
        WHEN 'Priority' THEN CASE scope WHEN 'urgent' THEN 1 WHEN 'high' THEN 2
                                        WHEN 'medium' THEN 3 WHEN 'low' THEN 4 END
        WHEN 'SLA plan' THEN CASE scope WHEN 'platinum' THEN 1 WHEN 'gold' THEN 2
                                        WHEN 'standard' THEN 3 END
        ELSE 0
    END,
    avg_frt_min;
