-- SQLite schema for the Support Metrics & Bug Trend Dashboard.
-- Source data: synthetic_it_support_tickets.csv (Kaggle: ahsanneural/synthetic-it-support-tickets,
-- 100,000 IT support tickets, Jan 2022 - Dec 2025, CC BY 4.0). Loaded by scripts/load_sqlite.py.
--
-- PostgreSQL/Supabase equivalent: db/schema.postgres.sql

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_ticket_metrics;
DROP TABLE IF EXISTS ticket_tags;
DROP TABLE IF EXISTS ticket_frt;
DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS tag_catalog;

CREATE TABLE tickets (
    ticket_id              TEXT PRIMARY KEY,
    created_at             TEXT NOT NULL,          -- ISO-8601 'YYYY-MM-DDTHH:MM:SS'
    customer_id            TEXT NOT NULL,
    customer_segment       TEXT NOT NULL,
    channel                TEXT NOT NULL,
    product_area           TEXT NOT NULL,
    issue_type             TEXT NOT NULL,
    priority               TEXT NOT NULL,
    status                 TEXT NOT NULL,
    sla_plan               TEXT NOT NULL,
    initial_message        TEXT NOT NULL,
    agent_first_reply      TEXT NOT NULL,
    resolution_summary     TEXT,
    resolution_time_hours  REAL,
    reopened               INTEGER NOT NULL CHECK (reopened IN (0, 1)),
    customer_sentiment     TEXT NOT NULL,
    csat_score             INTEGER NOT NULL CHECK (csat_score BETWEEN 0 AND 5), -- 0 = unrated
    has_attachment         INTEGER NOT NULL CHECK (has_attachment IN (0, 1)),
    platform               TEXT NOT NULL,
    region                 TEXT
);

CREATE INDEX idx_tickets_created_at ON tickets (created_at);
CREATE INDEX idx_tickets_issue_type ON tickets (issue_type);
CREATE INDEX idx_tickets_product_area ON tickets (product_area);
CREATE INDEX idx_tickets_priority ON tickets (priority);
CREATE INDEX idx_tickets_status ON tickets (status);

-- First Response Time is NOT present in the raw Kaggle CSV (it has created_at,
-- agent_first_reply text, and resolution_time_hours, but no reply timestamp).
-- Because the source is itself a synthetic helpdesk dataset, the loader derives
-- a deterministic first_response_at with a documented seeded model so the FRT
-- SQL, dashboard, and brief can be demonstrated end-to-end. Replace these rows
-- with true timestamps when connecting a real helpdesk export; every query
-- keeps working unchanged. See docs/methodology.md for the exact formula.
CREATE TABLE ticket_frt (
    ticket_id              TEXT PRIMARY KEY REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    first_response_at      TEXT NOT NULL,
    first_response_minutes INTEGER NOT NULL CHECK (first_response_minutes >= 0),
    frt_target_minutes     INTEGER NOT NULL,      -- policy target used for SLA attainment
    frt_sla_met            INTEGER NOT NULL CHECK (frt_sla_met IN (0, 1)),
    derivation_method      TEXT NOT NULL DEFAULT 'seeded-lognormal-by-priority-and-sla-plan-v1'
);

CREATE INDEX idx_ticket_frt_sla_met ON ticket_frt (frt_sla_met);

-- Normalized many-to-many tag table (one row per ticket/tag pair).
--   tag_type = 'symptom'   -> what the customer reported (from issue_type + initial_message)
--   tag_type = 'component' -> which product area is involved (from product_area)
-- Symptom tags on issue_type='bug' tickets are the "recurring bug tags".
CREATE TABLE ticket_tags (
    ticket_id TEXT NOT NULL REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    tag_type  TEXT NOT NULL CHECK (tag_type IN ('symptom', 'component')),
    tag       TEXT NOT NULL,
    PRIMARY KEY (ticket_id, tag_type, tag)
);

CREATE INDEX idx_ticket_tags_lookup ON ticket_tags (tag_type, tag);
CREATE INDEX idx_ticket_tags_ticket ON ticket_tags (ticket_id);

CREATE TABLE tag_catalog (
    tag         TEXT PRIMARY KEY,
    tag_type    TEXT NOT NULL CHECK (tag_type IN ('symptom', 'component')),
    label       TEXT NOT NULL,
    description TEXT NOT NULL
);

-- Convenience view: normalized ticket metrics used by BI tools and ad-hoc SQL.
-- csat_rating converts the raw 0 ("not rated") to NULL; flags simplify aggregation.
CREATE VIEW v_ticket_metrics AS
SELECT
    t.ticket_id,
    t.created_at,
    substr(t.created_at, 1, 7) AS month,
    t.customer_id,
    t.customer_segment,
    t.channel,
    t.product_area,
    t.issue_type,
    t.priority,
    t.status,
    t.sla_plan,
    t.platform,
    t.region,
    t.reopened,
    t.customer_sentiment,
    t.has_attachment,
    t.resolution_time_hours,
    t.csat_score,
    NULLIF(t.csat_score, 0) AS csat_rating,
    CASE WHEN t.status = 'resolved' THEN 1 ELSE 0 END AS is_resolved,
    CASE WHEN t.status IN ('open', 'in_progress', 'on_hold') THEN 1 ELSE 0 END AS is_backlog,
    CASE WHEN t.priority IN ('high', 'urgent') THEN 1 ELSE 0 END AS is_high_urgent,
    CASE WHEN t.csat_score >= 4 THEN 1 WHEN t.csat_score BETWEEN 1 AND 3 THEN 0 END AS is_satisfied,
    CASE WHEN t.csat_score BETWEEN 1 AND 2 THEN 1 WHEN t.csat_score >= 3 THEN 0 END AS is_detractor,
    f.first_response_at,
    f.first_response_minutes,
    f.frt_target_minutes,
    f.frt_sla_met,
    ROUND((julianday(f.first_response_at) - julianday(t.created_at)) * 1440.0, 2) AS frt_minutes_from_timestamps
FROM tickets t
JOIN ticket_frt f ON f.ticket_id = t.ticket_id;
