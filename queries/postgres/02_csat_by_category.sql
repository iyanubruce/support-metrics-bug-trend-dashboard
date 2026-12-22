-- PostgreSQL / Supabase equivalent of queries/02_csat_by_category.sql
SELECT
    ticket_category,
    COUNT(*) AS tickets,
    COUNT(csat_rating) AS rated_tickets,
    ROUND(AVG(csat_rating)::numeric, 2) AS avg_csat,
    ROUND(100.0 * COUNT(*) FILTER (WHERE csat_rating >= 4) / COUNT(csat_rating), 1) AS pct_satisfied_4_5,
    ROUND(100.0 * COUNT(*) FILTER (WHERE csat_rating <= 2) / COUNT(csat_rating), 1) AS pct_detractor_1_2,
    ROUND(AVG(EXTRACT(EPOCH FROM (first_response_at - ticket_created_at)) / 60.0)::numeric, 1) AS avg_frt_min
FROM tickets
GROUP BY ticket_category
ORDER BY avg_csat ASC;
