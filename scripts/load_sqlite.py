#!/usr/bin/env python3
"""Load data/support_tickets.csv into db/support_metrics.db using db/schema.sql.

Validates that first_response_minutes in the CSV matches the timestamp delta and
normalizes pipe-delimited bug_tags into the ticket_tags table.

Usage: python3 scripts/load_sqlite.py
"""
import csv
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "support_tickets.csv"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DB_PATH = ROOT / "db" / "support_metrics.db"

CSV_COLUMNS = [
    "ticket_id", "customer_id", "product_purchased", "date_of_purchase",
    "ticket_created_at", "ticket_type", "ticket_category", "ticket_subject",
    "ticket_description", "bug_tags", "ticket_priority", "ticket_channel",
    "first_response_at", "first_response_minutes", "resolved_at",
    "resolution_hours", "csat_rating", "ticket_status",
]


def to_nullable(value: str):
    return None if value == "" else value


def main() -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == CSV_COLUMNS, f"Unexpected CSV columns: {reader.fieldnames}"
        rows = list(reader)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(schema)
        with conn:
            conn.executemany(
                "INSERT INTO tickets (" + ", ".join(CSV_COLUMNS) + ") VALUES (" +
                ", ".join("?" for _ in CSV_COLUMNS) + ")",
                [
                    tuple(
                        to_nullable(r[col]) if col in ("resolved_at", "resolution_hours", "csat_rating")
                        else r[col]
                        for col in CSV_COLUMNS
                    )
                    for r in rows
                ],
            )
            tag_rows = [
                (r["ticket_id"], tag.strip())
                for r in rows
                for tag in r["bug_tags"].split("|")
                if tag.strip()
            ]
            conn.executemany(
                "INSERT INTO ticket_tags (ticket_id, tag) VALUES (?, ?)",
                tag_rows,
            )

        # Integrity check: recomputed FRT must match the source column.
        mismatch = conn.execute("""
            SELECT COUNT(*) FROM v_ticket_metrics
            WHERE ABS(frt_minutes_calc - frt_minutes_source) > 0.02
        """).fetchone()[0]
        assert mismatch == 0, f"{mismatch} FRT timestamp mismatches"

        tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        tags = conn.execute("SELECT COUNT(*) FROM ticket_tags").fetchone()[0]
        distinct_tags = conn.execute("SELECT COUNT(DISTINCT tag) FROM ticket_tags").fetchone()[0]
        print(f"Loaded {tickets} tickets and {tags} tag links ({distinct_tags} distinct tags) into {DB_PATH}")
        print("FRT timestamp integrity: OK")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
