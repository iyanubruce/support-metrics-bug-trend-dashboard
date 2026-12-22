-- Run AFTER importing data/support_tickets.csv into the tickets table.
-- Splits the pipe-delimited bug_tags column into normalized ticket_tags rows.

INSERT INTO ticket_tags (ticket_id, tag)
SELECT t.ticket_id, trim(tag)
FROM tickets t
CROSS JOIN LATERAL unnest(string_to_array(t.bug_tags, '|')) AS tag
WHERE trim(tag) <> ''
ON CONFLICT (ticket_id, tag) DO NOTHING;
