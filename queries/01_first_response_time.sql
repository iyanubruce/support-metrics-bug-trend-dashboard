-- 01. First Response Time (FRT) by scope: Overall, Issue type, Priority, SLA plan.
--
-- IMPORTANT: the raw Kaggle CSV has no reply timestamp, so ticket_frt.first_response_at
-- is a modeled field (see docs/methodology.md). The SQL is production-shaped: point
-- ticket_frt at real timestamps and every metric below works unchanged.
-- FRT = first_response_at - created_at, in minutes. SLA target is per-priority
-- policy (urgent 30m, high 2h, medium 8h, low 24h) stored in frt_target_minutes.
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
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY scope_type, scope ORDER BY frt_min) AS rn,
           COUNT(*)    OVER (PARTITION BY scope_type, scope) AS n
    FROM base
)
SELECT
    scope_type,
    scope,
    COUNT(*) AS tickets,
    ROUND(AVG(frt_min), 1) AS avg_frt_min,
    ROUND(MAX(CASE WHEN rn = (n + 1) / 2 THEN frt_min END), 1) AS median_frt_min,
    ROUND(MAX(CASE WHEN rn = CAST(ROUND(0.9 * n) AS INTEGER) THEN frt_min END), 1) AS p90_frt_min,
    ROUND(100.0 * AVG(frt_sla_met), 1) AS frt_sla_attainment_pct,
    ROUND(100.0 * (1.0 - AVG(frt_sla_met)), 1) AS frt_sla_breach_pct
FROM ranked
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
