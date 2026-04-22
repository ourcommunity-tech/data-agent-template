"""
Generate the sample synthetic nonprofit dataset used by the tutorial.

You do NOT need to run this — the CSV files are pre-generated and included
in the /data folder. This script is here so you can see how the sample data
was made, and so you can regenerate it if you want different numbers.

Run with:  python generate_sample_data.py
"""

import csv
import os
import random
from datetime import date, timedelta

random.seed(42)  # Reproducible

OUT_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(OUT_DIR, exist_ok=True)


# ----------------------------- Donors --------------------------------------
FIRST_NAMES = [
    "Avery", "Blake", "Cameron", "Dana", "Emerson", "Finley", "Gale", "Harper",
    "Indigo", "Jordan", "Kai", "Logan", "Morgan", "Noa", "Quinn", "Reese",
    "Sage", "Taylor", "Uri", "Vega", "Wren", "Xi", "Yael", "Zara",
    "Aisha", "Beatriz", "Chen", "Diego", "Elena", "Farouk", "Gabriela",
    "Hiro", "Imani", "Jamal", "Keiko", "Luca", "Mei", "Nadia", "Omar", "Priya",
]

LAST_NAMES = [
    "Alvarez", "Bennett", "Chen", "Davis", "Espinoza", "Flores", "Gupta",
    "Hassan", "Ito", "Jensen", "Kim", "Larsen", "Martin", "Nguyen", "Okafor",
    "Patel", "Quinn", "Rivera", "Singh", "Tanaka", "Ueda", "Valenzuela",
    "Washington", "Xu", "Yamamoto", "Zielinski",
]

CITIES = [
    ("Austin", "TX"), ("Dallas", "TX"), ("Houston", "TX"), ("San Antonio", "TX"),
    ("Fort Worth", "TX"), ("El Paso", "TX"), ("Lubbock", "TX"), ("Plano", "TX"),
    ("Arlington", "TX"), ("Waco", "TX"),
]

DONOR_TYPES = ["Individual", "Individual", "Individual", "Individual",
               "Foundation", "Corporate", "Recurring"]


def donor_rows(n=60):
    rows = []
    for i in range(1, n + 1):
        fn = random.choice(FIRST_NAMES)
        ln = random.choice(LAST_NAMES)
        city, state = random.choice(CITIES)
        dtype = random.choice(DONOR_TYPES)

        # Lifetime giving skewed — most give a little, a few give a lot.
        lifetime = int(random.lognormvariate(6.5, 1.1))
        lifetime = max(25, min(lifetime, 75000))

        # Prior-year vs this-year: most donors give roughly the same, some give
        # more, some give less. A small group gives zero this year (lapsed).
        last_year = int(lifetime * random.uniform(0.05, 0.35))
        lapse_roll = random.random()
        if lapse_roll < 0.18:
            this_year = 0  # Lapsed — didn't give this year
        elif lapse_roll < 0.55:
            this_year = int(last_year * random.uniform(0.4, 0.95))
        elif lapse_roll < 0.85:
            this_year = int(last_year * random.uniform(1.0, 1.4))
        else:
            this_year = int(last_year * random.uniform(1.5, 3.5))

        first_gift = date(2019, 1, 1) + timedelta(days=random.randint(0, 365 * 6))
        last_gift = first_gift + timedelta(days=random.randint(30, 365 * 2))

        rows.append({
            "donor_id": f"D{i:04d}",
            "first_name": fn,
            "last_name": ln,
            "donor_type": dtype,
            "city": city,
            "state": state,
            "first_gift_date": first_gift.isoformat(),
            "last_gift_date": last_gift.isoformat(),
            "lifetime_giving_usd": lifetime,
            "gave_last_year_usd": last_year,
            "gave_this_year_usd": this_year,
        })
    return rows


# ----------------------------- Grants --------------------------------------
FUNDERS = [
    "Meadow Foundation", "Rivertown Community Trust", "Southwest Education Fund",
    "Harper Family Foundation", "Public Health Initiative",
    "State Arts Council", "Fidelity Charitable DAF", "United Way Local",
    "Corporate Giving — Austin Energy", "Corporate Giving — HEB",
]

PROGRAMS = [
    "Youth Literacy", "Mental Health Access", "Food Security",
    "Workforce Development", "After-School STEM", "Housing Stability",
    "Senior Services",
]

GRANT_STATUS = ["Awarded", "Awarded", "Awarded", "Pending",
                "Declined", "Reporting Due", "Closed"]


def grant_rows(n=24):
    rows = []
    for i in range(1, n + 1):
        funder = random.choice(FUNDERS)
        program = random.choice(PROGRAMS)
        status = random.choice(GRANT_STATUS)

        # Grant sizes skewed — most are modest, a few are large.
        amount = int(random.lognormvariate(9.5, 0.9))
        amount = max(2500, min(amount, 250000))

        start = date(2024, 1, 1) + timedelta(days=random.randint(0, 730))
        end = start + timedelta(days=random.randint(180, 365 * 2))

        rows.append({
            "grant_id": f"G{i:03d}",
            "funder": funder,
            "program": program,
            "status": status,
            "amount_usd": amount,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "report_due_date": (end + timedelta(days=30)).isoformat(),
        })
    return rows


# ------------------------- Program budget ----------------------------------
def budget_rows():
    # One row per program. Budgeted vs actual. Some over, some under.
    rows = []
    for i, program in enumerate(PROGRAMS, start=1):
        budgeted = random.choice([50000, 75000, 100000, 125000, 150000, 200000])
        # Variance: most within +/- 15%, some programs significantly over.
        variance = random.uniform(-0.15, 0.28)
        actual = int(budgeted * (1 + variance))
        rows.append({
            "program_id": f"P{i:02d}",
            "program": program,
            "fiscal_year": 2025,
            "budgeted_usd": budgeted,
            "actual_spent_ytd_usd": actual,
            "variance_usd": actual - budgeted,
            "pct_of_budget_spent": round(actual / budgeted * 100, 1),
        })
    return rows


# ----------------------------- Write ---------------------------------------
def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    donors = donor_rows()
    grants = grant_rows()
    budgets = budget_rows()

    write_csv(
        os.path.join(OUT_DIR, "donors.csv"),
        donors,
        ["donor_id", "first_name", "last_name", "donor_type", "city", "state",
         "first_gift_date", "last_gift_date", "lifetime_giving_usd",
         "gave_last_year_usd", "gave_this_year_usd"],
    )
    write_csv(
        os.path.join(OUT_DIR, "grants.csv"),
        grants,
        ["grant_id", "funder", "program", "status", "amount_usd",
         "start_date", "end_date", "report_due_date"],
    )
    write_csv(
        os.path.join(OUT_DIR, "program_budget.csv"),
        budgets,
        ["program_id", "program", "fiscal_year", "budgeted_usd",
         "actual_spent_ytd_usd", "variance_usd", "pct_of_budget_spent"],
    )
