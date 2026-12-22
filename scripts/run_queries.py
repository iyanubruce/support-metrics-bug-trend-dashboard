#!/usr/bin/env python3
"""Run all SQL analyses against db/support_metrics.db and export results/.

Outputs one CSV per query plus results/metrics-summary.json, which the local
dashboard preview and the Monthly Product Feedback Brief are generated from.

Usage: python3 scripts/run_queries.py
"""
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "support_metrics.db"
QUERY_DIR = ROOT / "queries"
RESULTS_DIR = ROOT / "results"

QUERY_FILES = [
    "01_first_response_time.sql",
    "02_csat_by_category.sql",
    "03_top_recurring_bug_tags.sql",
    "04_monthly_bug_trend.sql",
    "05_monthly_kpis.sql",
    "06_engineering_priority_score.sql",
]


def dicts_from_conn(conn: sqlite3.Connection, sql: str) -> list[dict]:
    cur = conn.execute(sql)
    columns = [c[0] for c in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def export_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        outputs = {}
        for name in QUERY_FILES:
            rows = dicts_from_conn(conn, (QUERY_DIR / name).read_text(encoding="utf-8"))
            out = RESULTS_DIR / name.replace(".sql", ".csv")
            export_csv(out, rows)
            outputs[name.replace(".sql", "")] = rows
            print(f"{name}: {len(rows)} rows -> results/{out.name}")

        overall_frt = next(r for r in outputs["01_first_response_time"] if r["scope_type"] == "Overall")
        kpis = {r["month"]: r for r in outputs["05_monthly_kpis"]}
        csat = {r["ticket_category"]: r for r in outputs["02_csat_by_category"]}
        tags = outputs["03_top_recurring_bug_tags"]
        summary = {
            "ticket_count": conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0],
            "date_range": {
                "from": conn.execute("SELECT MIN(ticket_created_at) FROM tickets").fetchone()[0],
                "to": conn.execute("SELECT MAX(ticket_created_at) FROM tickets").fetchone()[0],
            },
            "overall_frt": overall_frt,
            "csat_by_category": outputs["02_csat_by_category"],
            "top_bug_tags": tags[:3],
            "monthly_kpis": outputs["05_monthly_kpis"],
            "november_vs_october": {
                "ticket_delta_pct": round(
                    100.0 * (kpis["2026-11"]["tickets"] - kpis["2026-10"]["tickets"]) / kpis["2026-10"]["tickets"], 1
                ),
                "csat_delta": round(kpis["2026-11"]["avg_csat"] - kpis["2026-10"]["avg_csat"], 2),
                "frt_delta_min": round(kpis["2026-11"]["avg_frt_min"] - kpis["2026-10"]["avg_frt_min"], 1),
            },
            "lowest_csat_category": min(csat.items(), key=lambda kv: kv[1]["avg_csat"])[0],
        }
        (RESULTS_DIR / "metrics-summary.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        print("Wrote results/metrics-summary.json")

        # Normalized tag-level CSV for Looker Studio (avoids string splitting in BI).
        tag_rows = dicts_from_conn(conn, """
            SELECT
                tt.ticket_id,
                tt.tag,
                substr(t.ticket_created_at, 1, 7) AS month,
                t.ticket_category,
                t.ticket_priority,
                t.ticket_channel,
                t.ticket_status,
                t.csat_rating,
                ROUND((julianday(t.first_response_at) - julianday(t.ticket_created_at)) * 1440.0, 1) AS frt_minutes
            FROM ticket_tags tt
            JOIN tickets t ON t.ticket_id = tt.ticket_id
            ORDER BY tt.ticket_id, tt.tag
        """)
        export_csv(ROOT / "data" / "looker_bug_tags.csv", tag_rows)
        print(f"Wrote data/looker_bug_tags.csv ({len(tag_rows)} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
