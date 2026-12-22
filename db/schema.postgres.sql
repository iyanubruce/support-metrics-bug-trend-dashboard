-- PostgreSQL / Supabase equivalent of db/schema.sql.
-- Run in the Supabase SQL Editor, then import data/support_tickets.csv with
-- Table Editor -> Import -> CSV (or use `psql \\copy`).

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id             TEXT PRIMARY KEY,
    customer_id           TEXT NOT NULL,
    product_purchased     TEXT NOT NULL,
    date_of_purchase      DATE NOT NULL,
    ticket_created_at     TIMESTAMPTZ NOT NULL,
    ticket_type           TEXT NOT NULL,
    ticket_category       TEXT NOT NULL,
    ticket_subject        TEXT NOT NULL,
    ticket_description    TEXT NOT NULL,
    bug_tags              TEXT NOT NULL DEFAULT '',
    ticket_priority       TEXT NOT NULL,
    ticket_channel        TEXT NOT NULL,
    first_response_at     TIMESTAMPTZ NOT NULL,
    first_response_minutes INTEGER NOT NULL CHECK (first_response_minutes >= 0),
    resolved_at           TIMESTAMPTZ,
    resolution_hours      NUMERIC(10, 2),
    csat_rating           SMALLINT CHECK (csat_rating IS NULL OR csat_rating BETWEEN 1 AND 5),
    ticket_status         TEXT NOT NULL CHECK (ticket_status IN ('Open', 'Closed'))
);

CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets (ticket_created_at);
CREATE INDEX IF NOT EXISTS idx_tickets_category   ON tickets (ticket_category);
CREATE INDEX IF NOT EXISTS idx_tickets_csat       ON tickets (csat_rating);
CREATE INDEX IF NOT EXISTS idx_tickets_priority   ON tickets (ticket_priority);

CREATE TABLE IF NOT EXISTS ticket_tags (
    ticket_id TEXT NOT NULL REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    tag       TEXT NOT NULL,
    PRIMARY KEY (ticket_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_ticket_tags_tag ON ticket_tags (tag);

-- After importing data/support_tickets.csv, run
-- db/populate_ticket_tags.postgres.sql to fill ticket_tags from the
-- pipe-delimited bug_tags column.

CREATE OR REPLACE VIEW v_ticket_metrics AS
SELECT
    t.ticket_id,
    t.ticket_created_at,
    to_char(t.ticket_created_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month,
    t.ticket_category,
    t.ticket_priority,
    t.ticket_channel,
    t.ticket_status,
    t.csat_rating,
    ROUND(EXTRACT(EPOCH FROM (t.first_response_at - t.ticket_created_at)) / 60.0, 2) AS frt_minutes_calc,
    t.first_response_minutes AS frt_minutes_source,
    t.resolution_hours
FROM tickets t;
