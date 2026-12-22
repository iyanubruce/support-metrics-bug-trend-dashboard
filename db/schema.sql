-- SQLite schema for the Support Metrics & Bug Trend Dashboard.
-- Timestamps are stored as 'YYYY-MM-DD HH:MM:SS' in UTC so SQLite's julianday()
-- can compute First Response Time directly in SQL.
-- PostgreSQL/Supabase equivalent: db/schema.postgres.sql

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_ticket_metrics;
DROP TABLE IF EXISTS ticket_tags;
DROP TABLE IF EXISTS tickets;

CREATE TABLE tickets (
    ticket_id            TEXT PRIMARY KEY,
    customer_id          TEXT NOT NULL,
    product_purchased    TEXT NOT NULL,
    date_of_purchase     TEXT NOT NULL,
    ticket_created_at    TEXT NOT NULL,
    ticket_type          TEXT NOT NULL,
    ticket_category      TEXT NOT NULL,
    ticket_subject       TEXT NOT NULL,
    ticket_description   TEXT NOT NULL,
    bug_tags             TEXT NOT NULL DEFAULT '',
    ticket_priority      TEXT NOT NULL,
    ticket_channel       TEXT NOT NULL,
    first_response_at    TEXT NOT NULL,
    first_response_minutes INTEGER NOT NULL CHECK (first_response_minutes >= 0),
    resolved_at          TEXT,
    resolution_hours     REAL,
    csat_rating          INTEGER CHECK (csat_rating IS NULL OR csat_rating BETWEEN 1 AND 5),
    ticket_status        TEXT NOT NULL CHECK (ticket_status IN ('Open', 'Closed'))
);

CREATE INDEX idx_tickets_created_at ON tickets (ticket_created_at);
CREATE INDEX idx_tickets_category   ON tickets (ticket_category);
CREATE INDEX idx_tickets_csat       ON tickets (csat_rating);
CREATE INDEX idx_tickets_priority   ON tickets (ticket_priority);

-- Normalized many-to-many table so recurring bug tags can be aggregated with a
-- simple JOIN instead of brittle string parsing in every query.
CREATE TABLE ticket_tags (
    ticket_id TEXT NOT NULL REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    tag       TEXT NOT NULL,
    PRIMARY KEY (ticket_id, tag)
);

CREATE INDEX idx_ticket_tags_tag ON ticket_tags (tag);

-- Convenience view: FRT recomputed from raw timestamps, not taken on faith
-- from the source column. Useful for verifying CSV integrity.
CREATE VIEW v_ticket_metrics AS
SELECT
    t.ticket_id,
    t.ticket_created_at,
    substr(t.ticket_created_at, 1, 7) AS month,
    t.ticket_category,
    t.ticket_priority,
    t.ticket_channel,
    t.ticket_status,
    t.csat_rating,
    ROUND((julianday(t.first_response_at) - julianday(t.ticket_created_at)) * 1440.0, 2) AS frt_minutes_calc,
    t.first_response_minutes AS frt_minutes_source,
    t.resolution_hours
FROM tickets t;
