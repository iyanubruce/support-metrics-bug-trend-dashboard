-- 02. Customer Satisfaction (CSAT, 1-5) by ticket category.
-- Unrated (open) tickets are excluded from CSAT averages but counted in tickets.
-- Also shows satisfied (4-5) and detractor (1-2) shares plus average FRT for context.
SELECT
    ticket_category,
    COUNT(*) AS tickets,
    COUNT(csat_rating) AS rated_tickets,
    ROUND(AVG(csat_rating), 2) AS avg_csat,
    ROUND(100.0 * SUM(CASE WHEN csat_rating >= 4 THEN 1 ELSE 0 END) / COUNT(csat_rating), 1) AS pct_satisfied_4_5,
    ROUND(100.0 * SUM(CASE WHEN csat_rating <= 2 THEN 1 ELSE 0 END) / COUNT(csat_rating), 1) AS pct_detractor_1_2,
    ROUND(AVG((julianday(first_response_at) - julianday(ticket_created_at)) * 1440.0), 1) AS avg_frt_min
FROM tickets
GROUP BY ticket_category
ORDER BY avg_csat ASC;
