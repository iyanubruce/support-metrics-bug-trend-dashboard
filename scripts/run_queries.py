#!/usr/bin/env python3
"""Run all SQL analyses against db/support_metrics.db and export results/.

Outputs:
* results/<query>.csv            -- one CSV per SQL file in queries/
* results/metrics-summary.json   -- headline numbers used by the brief/README
* data/looker_tickets.csv        -- ticket-level Looker Studio source (100k rows)
* data/looker_bug_tags.csv       -- normalized ticket<->bug-tag Looker Studio source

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
DATA_DIR = ROOT / "data"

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
    path.parent.mkdir(parents=True, exist_ok=True)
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
        months_sorted = sorted(kpis)
        latest, previous = months_sorted[-1], months_sorted[-2]

        csat_rows = outputs["02_csat_by_category"]
        csat_issue = [r for r in csat_rows if r["dimension_type"] == "Issue type"]
        csat_area = [r for r in csat_rows if r["dimension_type"] == "Product area"]
        priority_rows = outputs["06_engineering_priority_score"]
        summary = {
            "ticket_count": conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0],
            "date_range": {
                "from": conn.execute("SELECT MIN(created_at) FROM tickets").fetchone()[0],
                "to": conn.execute("SELECT MAX(created_at) FROM tickets").fetchone()[0],
            },
            "overall_frt": overall_frt,
            "csat_overall": dicts_from_conn(conn, """
                SELECT COUNT(*) AS tickets,
                       COUNT(csat_rating) AS rated_tickets,
                       ROUND(100.0 * COUNT(csat_rating) / COUNT(*), 1) AS response_rate_pct,
                       ROUND(AVG(csat_rating), 2) AS avg_csat,
                       ROUND(100.0 * AVG(is_satisfied), 1) AS pct_satisfied_4_5,
                       ROUND(100.0 * AVG(is_detractor), 1) AS pct_detractor_1_2
                FROM v_ticket_metrics
            """)[0],
            "status_mix": dicts_from_conn(conn, """
                SELECT status, COUNT(*) AS tickets,
                       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM tickets), 1) AS pct
                FROM tickets GROUP BY status ORDER BY tickets DESC
            """),
            "backlog": dicts_from_conn(conn, """
                SELECT SUM(is_backlog) AS backlog_tickets,
                       ROUND(100.0 * AVG(is_backlog), 1) AS pct_backlog,
                       SUM(CASE WHEN is_backlog = 1 AND is_high_urgent = 1 THEN 1 ELSE 0 END) AS high_urgent_backlog
                FROM v_ticket_metrics
            """)[0],
            "csat_by_issue_type": csat_issue,
            "csat_by_product_area": csat_area,
            "top_bug_tags_by_priority": priority_rows,
            "monthly_kpis": outputs["05_monthly_kpis"],
            "latest_month": {
                "month": latest,
                "previous_month": previous,
                "ticket_delta_pct": round(
                    100.0 * (kpis[latest]["tickets"] - kpis[previous]["tickets"]) / kpis[previous]["tickets"], 1
                ),
                "csat_delta": round(kpis[latest]["avg_csat"] - kpis[previous]["avg_csat"], 2),
                "frt_delta_min": round(kpis[latest]["avg_frt_min"] - kpis[previous]["avg_frt_min"], 1),
                "frt_sla_attainment_delta_pp": round(
                    kpis[latest]["frt_sla_attainment_pct"] - kpis[previous]["frt_sla_attainment_pct"], 1
                ),
                "bug_ticket_delta": kpis[latest]["bug_tickets"] - kpis[previous]["bug_tickets"],
            },
            "lowest_csat_issue_type": min(csat_issue, key=lambda r: r["avg_csat"])["category"],
            "highest_csat_issue_type": max(csat_issue, key=lambda r: r["avg_csat"])["category"],
        }
        (RESULTS_DIR / "metrics-summary.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8"
        )
        print("Wrote results/metrics-summary.json")

        # ---- Looker Studio data sources ------------------------------------
        # 1) Ticket-level export with clean, BI-ready fields.
        looker_tickets = dicts_from_conn(conn, """
            SELECT
                v.ticket_id,
                v.created_at,
                v.month,
                v.customer_segment,
                v.channel,
                v.product_area,
                v.issue_type,
                v.priority,
                v.status,
                v.sla_plan,
                v.platform,
                v.region,
                v.customer_sentiment,
                v.reopened,
                v.has_attachment,
                v.resolution_time_hours,
                v.csat_score,
                v.csat_rating,
                v.is_satisfied,
                v.is_detractor,
                v.is_backlog,
                v.is_resolved,
                v.is_high_urgent,
                v.first_response_at,
                v.first_response_minutes,
                v.frt_target_minutes,
                v.frt_sla_met,
                CASE WHEN v.frt_sla_met = 0 THEN 1 ELSE 0 END AS sla_breach_flag,
                CASE WHEN v.issue_type = 'bug' THEN 1 ELSE 0 END AS is_bug,
                (SELECT tt.tag FROM ticket_tags tt
                  WHERE tt.ticket_id = v.ticket_id AND tt.tag_type = 'symptom') AS symptom_tag
            FROM v_ticket_metrics v
            ORDER BY v.created_at
        """)
        export_csv(DATA_DIR / "looker_tickets.csv", looker_tickets)
        print(f"Wrote data/looker_tickets.csv ({len(looker_tickets):,} rows)")

        # 2) Normalized bug-tag rows for recurring-tag and trend charts (blend on ticket_id).
        looker_tags = dicts_from_conn(conn, """
            SELECT
                v.ticket_id,
                tt.tag,
                v.month,
                v.product_area,
                v.priority,
                v.status,
                v.csat_rating,
                v.is_satisfied,
                v.is_backlog,
                v.is_high_urgent,
                v.reopened,
                v.first_response_minutes,
                v.frt_sla_met,
                CASE WHEN v.frt_sla_met = 0 THEN 1 ELSE 0 END AS sla_breach_flag
            FROM v_ticket_metrics v
            JOIN ticket_tags tt ON tt.ticket_id = v.ticket_id AND tt.tag_type = 'symptom'
            WHERE v.issue_type = 'bug'
            ORDER BY v.ticket_id, tt.tag
        """)
        export_csv(DATA_DIR / "looker_bug_tags.csv", looker_tags)
        print(f"Wrote data/looker_bug_tags.csv ({len(looker_tags):,} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
