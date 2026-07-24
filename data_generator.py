"""
data_generator.py
------------------
Generates realistic, randomized sample sales data for the
Global Sales Intelligence Dashboard and writes it to sample_data.json.

Run:
    python data_generator.py
"""

import json
import random
from datetime import date, timedelta

random.seed(42)

# ---------------------------------------------------------------------------
# Reference / dimension data
# ---------------------------------------------------------------------------

COUNTRIES = [
    # name, iso3, region/continent
    ("United States", "USA", "North America"),
    ("Canada", "CAN", "North America"),
    ("Mexico", "MEX", "North America"),
    ("Brazil", "BRA", "South America"),
    ("Argentina", "ARG", "South America"),
    ("United Kingdom", "GBR", "Europe"),
    ("Germany", "DEU", "Europe"),
    ("France", "FRA", "Europe"),
    ("Italy", "ITA", "Europe"),
    ("Spain", "ESP", "Europe"),
    ("Netherlands", "NLD", "Europe"),
    ("Indonesia", "IDN", "Asia"),
    ("Japan", "JPN", "Asia"),
    ("China", "CHN", "Asia"),
    ("India", "IND", "Asia"),
    ("Singapore", "SGP", "Asia"),
    ("South Korea", "KOR", "Asia"),
    ("Australia", "AUS", "Oceania"),
    ("South Africa", "ZAF", "Africa"),
    ("Nigeria", "NGA", "Africa"),
    ("Egypt", "EGY", "Africa"),
    ("United Arab Emirates", "ARE", "Middle East"),
]

PRODUCTS_BY_CATEGORY = {
    "Electronics": ["Laptop", "Smartphone", "Monitor", "Tablet", "Headphones"],
    "Furniture": ["Office Desk", "Ergonomic Chair", "Bookshelf", "Filing Cabinet"],
    "Office Supplies": ["Printer Paper", "Ink Cartridge", "Stapler", "Notebook Set"],
    "Software": ["CRM License", "Analytics Suite", "Cloud Storage Plan", "Security Package"],
    "Apparel": ["Corporate Polo", "Branded Jacket", "Uniform Set", "Safety Vest"],
}

BASE_UNIT_PRICE = {
    "Electronics": (300, 1800),
    "Furniture": (120, 900),
    "Office Supplies": (5, 60),
    "Software": (50, 500),
    "Apparel": (20, 150),
}

SEGMENTS = ["Consumer", "Corporate", "Small Business", "Enterprise"]

SALES_REPS = [
    "Amara Chen", "Diego Ramirez", "Sofia Rossi", "Liam O'Connor", "Nadia Putri",
    "Kenji Tanaka", "Fatima Al-Sayed", "Lucas Mendes", "Emma Fischer", "Ravi Shah",
    "Chloe Dubois", "Omar Haddad", "Ingrid Larsson", "Marcus Johnson", "Yuki Sato",
]

CHANNELS = ["Online", "Retail Partner", "Direct Sales", "Distributor"]
ORDER_STATUS = ["Completed", "Completed", "Completed", "Completed", "Pending", "Cancelled"]

START_DATE = date(2024, 1, 1)
END_DATE = date(2026, 6, 30)
NUM_RECORDS = 2400


def random_date(start: date, end: date) -> date:
    delta_days = (end - start).days
    return start + timedelta(days=random.randint(0, delta_days))


def generate_records(n: int):
    records = []
    for i in range(1, n + 1):
        country_name, iso3, region = random.choice(COUNTRIES)
        category = random.choice(list(PRODUCTS_BY_CATEGORY.keys()))
        product = random.choice(PRODUCTS_BY_CATEGORY[category])
        segment = random.choice(SEGMENTS)
        rep = random.choice(SALES_REPS)
        channel = random.choice(CHANNELS)
        status = random.choice(ORDER_STATUS)

        low, high = BASE_UNIT_PRICE[category]
        unit_price = round(random.uniform(low, high), 2)
        units = random.randint(1, 50)
        revenue = round(unit_price * units, 2)
        cost_ratio = random.uniform(0.55, 0.82)
        cost = round(revenue * cost_ratio, 2)
        profit = round(revenue - cost, 2)
        order_date = random_date(START_DATE, END_DATE)

        records.append({
            "order_id": f"ORD-{100000 + i}",
            "date": order_date.isoformat(),
            "country": country_name,
            "country_code": iso3,
            "region": region,
            "category": category,
            "product": product,
            "segment": segment,
            "sales_rep": rep,
            "channel": channel,
            "order_status": status,
            "units": units,
            "unit_price": unit_price,
            "revenue": revenue,
            "cost": cost,
            "profit": profit,
        })
    return records


def main():
    data = generate_records(NUM_RECORDS)
    out_path = "sample_data.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Wrote {len(data)} records to {out_path}")


if __name__ == "__main__":
    main()
