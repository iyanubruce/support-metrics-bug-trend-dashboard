#!/usr/bin/env python3
"""Generate a deterministic 500-row SaaS support ticket CSV.

Schema is modeled on the CC0 Kaggle dataset
`suraj520/customer-support-ticket-dataset` (Customer Support Ticket Dataset),
extended with normalized timestamps, categories, and bug tags so FRT, CSAT by
category, and recurring bug trends can be computed in SQL.

Usage: python3 scripts/generate_dataset.py [--out data/support_tickets.csv]
"""
import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 20261130
TOTAL_ROWS = 500
START = datetime(2026, 9, 1, 7, 0, tzinfo=timezone.utc)
END = datetime(2026, 11, 30, 21, 0, tzinfo=timezone.utc)

PRODUCTS = [
    "CloudSync Pro", "CloudSync Business", "Analytics Suite",
    "API Platform", "Mobile App", "Billing Portal",
]
CATEGORIES = [
    "Bug / Defect", "Performance & Reliability", "Billing & Subscription",
    "Account & Access", "How-To / Product Usage", "Feature Request",
]
CHANNELS = ["Email", "Chat", "Portal", "Phone"]
PRIORITIES = ["P1 - Urgent", "P2 - High", "P3 - Normal", "P4 - Low"]

# Category weights; bug and performance dominate to make trend analysis meaningful.
CATEGORY_WEIGHTS = [0.34, 0.20, 0.13, 0.12, 0.13, 0.08]
CHANNEL_WEIGHTS = [0.35, 0.34, 0.23, 0.08]
PRIORITY_WEIGHTS = [0.09, 0.27, 0.48, 0.16]

# Bug tags with (base share, CSAT center, FRT center minutes, monthly trajectory).
# Trajectory is monthly multiplier for [Sep, Oct, Nov] to simulate a v2.4 regression.
BUG_TAGS = {
    "webhook-retry-storm":   {"base": 0.26, "csat": 2.1, "frt": 72, "trend": [0.6, 1.0, 2.4]},
    "csv-export-timeout":    {"base": 0.22, "csat": 2.4, "frt": 56, "trend": [0.8, 1.0, 1.7]},
    "sso-login-loop":        {"base": 0.18, "csat": 2.2, "frt": 61, "trend": [0.5, 0.9, 2.1]},
    "dashboard-slow-load":   {"base": 0.14, "csat": 3.0, "frt": 34, "trend": [1.1, 1.0, 0.9]},
    "mobile-push-delay":     {"base": 0.10, "csat": 3.1, "frt": 38, "trend": [1.0, 1.0, 0.8]},
    "api-401-key-expiry":    {"base": 0.06, "csat": 3.6, "frt": 24, "trend": [1.0, 1.0, 1.0]},
    "billing-invoice-dup":   {"base": 0.04, "csat": 2.7, "frt": 45, "trend": [0.9, 1.0, 1.2]},
}
SECONDARY_TAG_CHANCE = 0.18

SUBJECTS = {
    "webhook-retry-storm": ("Webhooks firing in an infinite retry loop", "After the v2.4 release, our endpoint receives the same event repeatedly and our queue is backing up."),
    "csv-export-timeout": ("CSV export times out on large date ranges", "Exporting more than 50k rows fails with a gateway timeout after about two minutes."),
    "sso-login-loop": ("SAML SSO redirects back to the login screen", "Users with Okta SAML are stuck in a redirect loop after the recent identity settings change."),
    "dashboard-slow-load": ("Analytics dashboard takes 20+ seconds to load", "The overview page hangs on accounts with many active projects."),
    "mobile-push-delay": ("Push notifications arrive hours late", "Mobile alert delivery is delayed during peak hours."),
    "api-401-key-expiry": ("Integration returns 401 after key rotation", "Our nightly sync rejected the old API token with an empty 401 response."),
    "billing-invoice-dup": ("Duplicate invoice generated on upgrade", "Upgrading a plan created two invoices for the same billing period."),
}
NON_BUG_SUBJECTS = {
    "Billing & Subscription": [
        ("Clarification on prorated upgrade charges", "Customer asks how proration is calculated mid-cycle."),
        ("Update billing contact and invoice email", "Request to change the invoice recipient address."),
        ("Download past invoices for accounting", "Need PDF invoices for the last quarter."),
    ],
    "Account & Access": [
        ("Add a new teammate with admin role", "Request to invite a colleague and grant admin permissions."),
        ("Reset password for locked account", "Account locked after repeated failed sign-in attempts."),
        ("Transfer workspace ownership", "Owner left the company and needs ownership reassigned."),
    ],
    "How-To / Product Usage": [
        ("How to schedule a recurring report", "Guidance on setting up a weekly email report."),
        ("Filtering events by custom tag", "User wants to segment analytics by a custom tag."),
        ("Connect a staging environment", "Steps to register a second environment in settings."),
    ],
    "Feature Request": [
        ("Request: dark mode for analytics views", "Team would like a dark theme for the dashboard."),
        ("Request: Slack alerts for quota thresholds", "Notify a channel when API usage passes 80%."),
        ("Request: bulk edit of user roles", "Manage permissions for many users at once."),
    ],
}
NON_BUG_CSAT = {
    "Billing & Subscription": 3.9,
    "Account & Access": 3.8,
    "How-To / Product Usage": 4.3,
    "Feature Request": 4.1,
}
NON_BUG_FRT = {
    "Billing & Subscription": 20,
    "Account & Access": 18,
    "How-To / Product Usage": 14,
    "Feature Request": 26,
}


def clamp_csat(value: float) -> int:
    return max(1, min(5, int(round(value))))


def pick_bug_tag(rng: random.Random, month_idx: int) -> str:
    weights = [spec["base"] * spec["trend"][month_idx] for spec in BUG_TAGS.values()]
    total = sum(weights)
    r = rng.random() * total
    cumulative = 0.0
    for tag, weight in zip(BUG_TAGS, weights):
        cumulative += weight
        if r <= cumulative:
            return tag
    return list(BUG_TAGS)[-1]


def fmt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def generate() -> list[dict]:
    rng = random.Random(SEED)
    span_seconds = int((END - START).total_seconds())
    rows = []

    for i in range(1, TOTAL_ROWS + 1):
        created = START + timedelta(seconds=rng.randint(0, span_seconds))
        month_idx = created.month - 9  # 0=Sep, 1=Oct, 2=Nov
        category = rng.choices(CATEGORIES, weights=CATEGORY_WEIGHTS, k=1)[0]
        channel = rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0]
        priority = rng.choices(PRIORITIES, weights=PRIORITY_WEIGHTS, k=1)[0]
        product = rng.choice(PRODUCTS)
        purchase_date = (created - timedelta(days=rng.randint(10, 400))).date()

        is_bug = category in ("Bug / Defect", "Performance & Reliability")
        if is_bug:
            primary_tag = pick_bug_tag(rng, month_idx)
            spec = BUG_TAGS[primary_tag]
            tags = [primary_tag]
            if rng.random() < SECONDARY_TAG_CHANCE:
                secondary = rng.choice([t for t in BUG_TAGS if t != primary_tag])
                tags.append(secondary)
            subject, description = SUBJECTS[primary_tag]
            frt_center = spec["frt"] * (0.9 if channel == "Chat" else 1.15 if channel == "Email" else 1.0)
            csat_center = spec["csat"]
        else:
            tags = []
            subject, description = rng.choice(NON_BUG_SUBJECTS[category])
            frt_center = NON_BUG_FRT[category] * (0.85 if channel == "Chat" else 1.1)
            csat_center = NON_BUG_CSAT[category]

        # Log-normal-ish jitter for realistic right-skewed FRT.
        frt_minutes = max(3, int(round(rng.lognormvariate(0.0, 0.45) * frt_center)))
        first_response = created + timedelta(minutes=frt_minutes)

        # ~92% resolved; unresolved tickets have NULL resolution and CSAT.
        resolved = rng.random() < 0.92
        if resolved:
            resolution_hours = max(0.5, frt_minutes / 60 + rng.lognormvariate(1.4, 0.7))
            resolved_at = created + timedelta(hours=resolution_hours)
            csat = clamp_csat(rng.gauss(csat_center, 0.75))
            status = "Closed"
        else:
            resolved_at = None
            csat = ""
            status = "Open"

        rows.append({
            "ticket_id": f"TKT-{10001 + i}",
            "customer_id": f"CUS-{rng.randint(1001, 1240)}",
            "product_purchased": product,
            "date_of_purchase": purchase_date.isoformat(),
            "ticket_created_at": fmt(created),
            "ticket_type": "Technical Issue" if is_bug else rng.choice(["Billing", "Account", "Question", "Feature Request"]),
            "ticket_category": category,
            "ticket_subject": subject,
            "ticket_description": description,
            "bug_tags": "|".join(tags),
            "ticket_priority": priority,
            "ticket_channel": channel,
            "first_response_at": fmt(first_response),
            "first_response_minutes": frt_minutes,
            "resolved_at": fmt(resolved_at) if resolved_at else "",
            "resolution_hours": round((resolved_at - created).total_seconds() / 3600, 2) if resolved_at else "",
            "csat_rating": csat,
            "ticket_status": status,
        })

    rows.sort(key=lambda r: r["ticket_created_at"])
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/support_tickets.csv")
    args = parser.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = generate()
    fieldnames = list(rows[0])
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} tickets to {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
