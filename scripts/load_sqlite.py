#!/usr/bin/env python3
"""Load the Kaggle IT support tickets dataset into db/support_metrics.db.

Raw source (not modified): synthetic_it_support_tickets.csv from
https://www.kaggle.com/datasets/ahsanneural/synthetic-it-support-tickets
(100,000 rows, Jan 2022 - Dec 2025, CC BY 4.0).

The loader reads the committed zip in data/raw/ (or an extracted CSV next to it),
applies db/schema.sql, and adds two clearly-labeled derived tables:

* ticket_frt  -- First Response Time, which is NOT in the raw CSV. Derived with a
                 deterministic seeded model by priority and SLA plan so the FRT
                 queries/dashboard can be demonstrated end-to-end.
* ticket_tags -- normalized symptom + component tags derived from issue_type,
                 initial_message, and product_area.

Usage:
    python3 scripts/load_sqlite.py
    python3 scripts/load_sqlite.py --postgres-csv data/postgres_import
"""
import argparse
import csv
import hashlib
import io
import math
import random
import sqlite3
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
ZIP_PATH = RAW_DIR / "synthetic-it-support-tickets.zip"
CSV_PATH = RAW_DIR / "synthetic_it_support_tickets.csv"
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DB_PATH = ROOT / "db" / "support_metrics.db"

RAW_COLUMNS = [
    "ticket_id", "created_at", "customer_id", "customer_segment", "channel",
    "product_area", "issue_type", "priority", "status", "sla_plan",
    "initial_message", "agent_first_reply", "resolution_summary",
    "resolution_time_hours", "reopened", "customer_sentiment", "csat_score",
    "has_attachment", "platform", "region",
]

# ---------------------------------------------------------------------------
# Derived FRT model (documented in docs/methodology.md)
# ---------------------------------------------------------------------------
# The raw dataset has no reply timestamp. Model: log-normal minutes by priority,
# scaled by the customer's SLA plan, then capped. Deterministic per ticket_id.
FRT_MODEL = {
    # priority: (median minutes, sigma, sla target minutes)
    "urgent": (20, 0.55, 30),
    "high": (60, 0.60, 120),
    "medium": (180, 0.65, 480),
    "low": (420, 0.70, 1440),
}
SLA_PLAN_MULTIPLIER = {"platinum": 0.75, "gold": 0.90, "standard": 1.0}
FRT_MIN_MINUTES = 2
FRT_MAX_MINUTES = 2880  # 48h
FRT_DERIVATION = "seeded-lognormal-by-priority-and-sla-plan-v1"

# ---------------------------------------------------------------------------
# Derived tag rules (documented in docs/data-dictionary.md)
# ---------------------------------------------------------------------------
SYMPTOM_RULES = {
    "bug": [
        ("not saving", "data-not-saving"),
        ("crashing", "app-crash"),
        ("error message", "error-on-click"),
    ],
    "performance": [
        ("timing out", "query-timeout"),
        ("very slow", "slow-page-load"),
        ("degraded", "performance-degradation"),
    ],
    "security_concern": [
        ("vulnerability", "security-vulnerability"),
        ("suspicious login", "suspicious-login"),
        ("encryption", "encryption-compliance"),
    ],
    "account_access": [
        ("2fa", "2fa-failure"),
        ("locked", "account-lockout"),
        ("password is incorrect", "password-incorrect"),
    ],
    "billing_problem": [
        ("charged twice", "duplicate-charge"),
        ("invoice", "invoice-error"),
        ("downgraded", "plan-billing-mismatch"),
    ],
    "feature_request": [
        ("customize", "feature-customization-request"),
        ("advanced options", "feature-advanced-options-request"),
        ("support in your product", "feature-new-integration-request"),
    ],
    "how_to": [
        ("setting up", "how-to-setup"),
        ("export my data", "how-to-export"),
        ("configure", "how-to-configure"),
    ],
    "other": [
        ("workspace", "general-workspace-check"),
        ("general question", "general-account-question"),
        ("not sure which category", "uncategorized-inquiry"),
    ],
}

SYMPTOM_LABELS = {
    "data-not-saving": ("Data not saving", "Changes to a feature are not persisted"),
    "app-crash": ("App / page crash", "Page keeps crashing when a section is opened"),
    "error-on-click": ("Error on click", "Error message shown after clicking a section"),
    "query-timeout": ("Query timeout", "Queries in a module time out"),
    "slow-page-load": ("Slow page load", "Module page takes a long time to load"),
    "performance-degradation": ("Performance degradation", "Overall performance degraded in recent days"),
    "security-vulnerability": ("Security vulnerability", "Suspected vulnerability in a module"),
    "suspicious-login": ("Suspicious login", "Customer noticed an unexpected login"),
    "encryption-compliance": ("Encryption / compliance question", "Request for encryption and compliance details"),
    "2fa-failure": ("2FA failure", "Two-factor authentication code not accepted"),
    "account-lockout": ("Account lockout", "Account locked after failed login attempts"),
    "password-incorrect": ("Password rejected", "Password reported as incorrect"),
    "duplicate-charge": ("Duplicate charge", "Charged twice in the same month"),
    "invoice-error": ("Invoice error", "Invoice amount does not match selected plan"),
    "plan-billing-mismatch": ("Plan / billing mismatch", "Still billed for higher tier after downgrade"),
    "feature-customization-request": ("Customization request", "Request to customize a module"),
    "feature-advanced-options-request": ("Advanced options request", "Request for more advanced module options"),
    "feature-new-integration-request": ("New integration request", "Request for module support in the product"),
    "how-to-setup": ("How-to: setup", "Help setting up a module for a team"),
    "how-to-export": ("How-to: export", "Help exporting data from a module"),
    "how-to-configure": ("How-to: configure", "Help configuring a module"),
    "general-workspace-check": ("Workspace check", "General request to check workspace state"),
    "general-account-question": ("General account question", "General question about the account"),
    "uncategorized-inquiry": ("Uncategorized inquiry", "Customer unsure how to categorize the request"),
}

COMPONENT_LABELS = {
    "analytics-dashboard": "Analytics dashboard",
    "api-integration": "API integration",
    "billing": "Billing",
    "data-export": "Data export",
    "login-auth": "Login / auth",
    "mobile-app": "Mobile app",
    "notifications": "Notifications",
}


def derive_symptom(issue_type: str, message: str) -> str:
    text = message.lower()
    for needle, tag in SYMPTOM_RULES.get(issue_type, []):
        if needle in text:
            return tag
    raise ValueError(f"Unmapped symptom for issue_type={issue_type!r}: {message!r}")


def derive_component(product_area: str) -> str:
    return product_area.replace("_", "-")


def derive_frt(ticket_id: str, created_at: datetime, priority: str, sla_plan: str):
    median, sigma, target = FRT_MODEL[priority]
    multiplier = SLA_PLAN_MULTIPLIER[sla_plan]
    seed = int(hashlib.sha256(ticket_id.encode("utf-8")).hexdigest()[:16], 16)
    rng = random.Random(seed)
    sampled = math.exp(rng.normalvariate(math.log(median), sigma)) * multiplier
    minutes = int(round(min(FRT_MAX_MINUTES, max(FRT_MIN_MINUTES, sampled))))
    first_response_at = created_at + timedelta(minutes=minutes)
    return (
        first_response_at.strftime("%Y-%m-%dT%H:%M:%S"),
        minutes,
        target,
        1 if minutes <= target else 0,
    )


def read_raw_rows() -> list[dict]:
    if CSV_PATH.exists():
        with CSV_PATH.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            assert reader.fieldnames == RAW_COLUMNS, f"Unexpected CSV columns: {reader.fieldnames}"
            return list(reader)
    if ZIP_PATH.exists():
        with zipfile.ZipFile(ZIP_PATH) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            assert len(csv_names) == 1, f"Expected one CSV in zip, found: {csv_names}"
            with zf.open(csv_names[0]) as raw:
                text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
                reader = csv.DictReader(text)
                assert reader.fieldnames == RAW_COLUMNS, f"Unexpected CSV columns: {reader.fieldnames}"
                return list(reader)
    raise FileNotFoundError(
        f"Missing raw data. Place the Kaggle zip at {ZIP_PATH} "
        f"(or extract synthetic_it_support_tickets.csv to {CSV_PATH})."
    )


def write_csv(path: Path, fieldnames: list[str], rows: list[tuple]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(fieldnames)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--postgres-csv",
        metavar="DIR",
        help="Also export tickets/frt/tags CSVs for PostgreSQL/Supabase import to DIR.",
    )
    args = parser.parse_args()

    rows = read_raw_rows()
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    ticket_rows = []
    frt_rows = []
    tag_rows = []
    bug_tag_counts: dict[str, int] = {}

    for r in rows:
        ticket_id = r["ticket_id"]
        created_at = datetime.strptime(r["created_at"], "%Y-%m-%dT%H:%M:%S")
        created_iso = created_at.strftime("%Y-%m-%dT%H:%M:%S")
        resolution_hours = float(r["resolution_time_hours"]) if r["resolution_time_hours"] else None
        region = r["region"] if r["region"] else None
        summary = r["resolution_summary"] if r["resolution_summary"] else None

        ticket_rows.append((
            ticket_id, created_iso, r["customer_id"], r["customer_segment"], r["channel"],
            r["product_area"], r["issue_type"], r["priority"], r["status"], r["sla_plan"],
            r["initial_message"], r["agent_first_reply"], summary, resolution_hours,
            int(r["reopened"]), r["customer_sentiment"], int(r["csat_score"]),
            int(r["has_attachment"]), r["platform"], region,
        ))

        first_at, minutes, target, met = derive_frt(ticket_id, created_at, r["priority"], r["sla_plan"])
        frt_rows.append((ticket_id, first_at, minutes, target, met, FRT_DERIVATION))

        symptom = derive_symptom(r["issue_type"], r["initial_message"])
        component = derive_component(r["product_area"])
        tag_rows.append((ticket_id, "symptom", symptom))
        tag_rows.append((ticket_id, "component", component))
        if r["issue_type"] == "bug":
            bug_tag_counts[symptom] = bug_tag_counts.get(symptom, 0) + 1

    catalog_rows = []
    for tag, (label, desc) in SYMPTOM_LABELS.items():
        catalog_rows.append((tag, "symptom", label, desc))
    for tag, label in COMPONENT_LABELS.items():
        catalog_rows.append((tag, "component", label, f"Tickets for the {label} product area"))

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(schema)
        with conn:
            conn.executemany(
                f"INSERT INTO tickets ({', '.join(RAW_COLUMNS)}) VALUES ({', '.join('?' for _ in RAW_COLUMNS)})",
                ticket_rows,
            )
            conn.executemany(
                "INSERT INTO ticket_frt (ticket_id, first_response_at, first_response_minutes, "
                "frt_target_minutes, frt_sla_met, derivation_method) VALUES (?, ?, ?, ?, ?, ?)",
                frt_rows,
            )
            conn.executemany(
                "INSERT INTO ticket_tags (ticket_id, tag_type, tag) VALUES (?, ?, ?)",
                tag_rows,
            )
            conn.executemany(
                "INSERT INTO tag_catalog (tag, tag_type, label, description) VALUES (?, ?, ?, ?)",
                catalog_rows,
            )

        # ---- Integrity checks ----
        mismatch = conn.execute("""
            SELECT COUNT(*) FROM v_ticket_metrics
            WHERE ABS(frt_minutes_from_timestamps - first_response_minutes) > 0.02
        """).fetchone()[0]
        assert mismatch == 0, f"{mismatch} FRT timestamp mismatches"

        no_tags = conn.execute("""
            SELECT COUNT(*) FROM tickets t
            WHERE NOT EXISTS (
                SELECT 1 FROM ticket_tags tt
                WHERE tt.ticket_id = t.ticket_id AND tt.tag_type = 'symptom'
            )
        """).fetchone()[0]
        assert no_tags == 0, f"{no_tags} tickets without a symptom tag"

        counts = {
            "tickets": conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0],
            "frt_rows": conn.execute("SELECT COUNT(*) FROM ticket_frt").fetchone()[0],
            "tag_links": conn.execute("SELECT COUNT(*) FROM ticket_tags").fetchone()[0],
            "distinct_tags": conn.execute("SELECT COUNT(DISTINCT tag) FROM ticket_tags").fetchone()[0],
        }
        print(f"Loaded {counts['tickets']:,} tickets, {counts['frt_rows']:,} FRT rows, "
              f"{counts['tag_links']:,} tag links ({counts['distinct_tags']} distinct tags) into {DB_PATH}")
        print(f"Bug tickets by symptom tag: {dict(sorted(bug_tag_counts.items(), key=lambda kv: -kv[1]))}")
        print("FRT timestamp integrity: OK")

        if args.postgres_csv:
            out = Path(args.postgres_csv)
            write_csv(
                out / "tickets.csv",
                RAW_COLUMNS,
                [tuple("" if v is None else v for v in row) for row in ticket_rows],
            )
            write_csv(
                out / "ticket_frt.csv",
                ["ticket_id", "first_response_at", "first_response_minutes", "frt_target_minutes",
                 "frt_sla_met", "derivation_method"],
                frt_rows,
            )
            write_csv(out / "ticket_tags.csv", ["ticket_id", "tag_type", "tag"], tag_rows)
            write_csv(out / "tag_catalog.csv", ["tag", "tag_type", "label", "description"], catalog_rows)
            print(f"Exported PostgreSQL import CSVs to {out}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
