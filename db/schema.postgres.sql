-- PostgreSQL / Supabase equivalent of db/schema.sql.
--
-- Recommended workflow:
--   1. Run `python3 scripts/load_sqlite.py --postgres-csv data/postgres_import`
--      to export tickets.csv, ticket_frt.csv, ticket_tags.csv, tag_catalog.csv
--      (with the derived FRT and tags already computed).
--   2. Run this script in the Supabase SQL Editor (or psql).
--   3. Import the CSVs (Table Editor -> Import, or psql \copy in the order below):
--        \copy tickets (ticket_id, created_at, customer_id, customer_segment, channel,
--              product_area, issue_type, priority, status, sla_plan, initial_message,
--              agent_first_reply, resolution_summary, resolution_time_hours, reopened,
--              customer_sentiment, csat_score, has_attachment, platform, region)
--              FROM 'data/postgres_import/tickets.csv' WITH (FORMAT csv, HEADER true);
--        \copy ticket_frt FROM 'data/postgres_import/ticket_frt.csv' WITH (FORMAT csv, HEADER true);
--        \copy ticket_tags FROM 'data/postgres_import/ticket_tags.csv' WITH (FORMAT csv, HEADER true);
--        \copy tag_catalog FROM 'data/postgres_import/tag_catalog.csv' WITH (FORMAT csv, HEADER true);
--
-- The derived tables are documented in docs/methodology.md and docs/data-dictionary.md.

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id              TEXT PRIMARY KEY,
    created_at             TIMESTAMPTZ NOT NULL,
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
    resolution_time_hours  NUMERIC(8, 2),
    reopened               SMALLINT NOT NULL CHECK (reopened IN (0, 1)),
    customer_sentiment     TEXT NOT NULL,
    csat_score             SMALLINT NOT NULL CHECK (csat_score BETWEEN 0 AND 5),
    has_attachment         SMALLINT NOT NULL CHECK (has_attachment IN (0, 1)),
    platform               TEXT NOT NULL,
    region                 TEXT
);

CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets (created_at);
CREATE INDEX IF NOT EXISTS idx_tickets_issue_type ON tickets (issue_type);
CREATE INDEX IF NOT EXISTS idx_tickets_product_area ON tickets (product_area);
CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets (priority);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets (status);

-- FRT is derived in the loader (raw Kaggle CSV has no reply timestamp).
CREATE TABLE IF NOT EXISTS ticket_frt (
    ticket_id              TEXT PRIMARY KEY REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    first_response_at      TIMESTAMPTZ NOT NULL,
    first_response_minutes INTEGER NOT NULL CHECK (first_response_minutes >= 0),
    frt_target_minutes     INTEGER NOT NULL,
    frt_sla_met            SMALLINT NOT NULL CHECK (frt_sla_met IN (0, 1)),
    derivation_method      TEXT NOT NULL DEFAULT 'seeded-lognormal-by-priority-and-sla-plan-v1'
);

CREATE TABLE IF NOT EXISTS ticket_tags (
    ticket_id TEXT NOT NULL REFERENCES tickets (ticket_id) ON DELETE CASCADE,
    tag_type  TEXT NOT NULL CHECK (tag_type IN ('symptom', 'component')),
    tag       TEXT NOT NULL,
    PRIMARY KEY (ticket_id, tag_type, tag)
);

CREATE INDEX IF NOT EXISTS idx_ticket_tags_lookup ON ticket_tags (tag_type, tag);

CREATE TABLE IF NOT EXISTS tag_catalog (
    tag         TEXT PRIMARY KEY,
    tag_type    TEXT NOT NULL CHECK (tag_type IN ('symptom', 'component')),
    label       TEXT NOT NULL,
    description TEXT NOT NULL
);

CREATE OR REPLACE VIEW v_ticket_metrics AS
SELECT
    t.ticket_id,
    t.created_at,
    to_char(t.created_at AT TIME ZONE 'UTC', 'YYYY-MM') AS month,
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
    ROUND((EXTRACT(EPOCH FROM (f.first_response_at - t.created_at)) / 60.0)::numeric, 2) AS frt_minutes_from_timestamps
FROM tickets t
JOIN ticket_frt f ON f.ticket_id = t.ticket_id;
