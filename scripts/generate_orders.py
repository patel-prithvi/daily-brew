"""Reproducible synthetic order generator for Daily Brew Part C.

Generates 1,000 total orders (4 original assignment samples + 996 synthetic
orders) in ``data/generated/orders.csv`` using Python's built-in modules and
``random.Random(42)``.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
import random
import re

RANDOM_SEED = 42
REFERENCE_DATE = datetime(2026, 12, 11, 8, 0, 0)
LOOKBACK_DAYS = 90
TOTAL_ORDERS = 1000
TARGET_CUSTOMERS = 350

SAMPLES_ORDERS_PATH = Path("data/samples/orders.csv")
GENERATED_ORDERS_PATH = Path("data/generated/orders.csv")

GENERATED_COLUMNS = [
    "order_id",
    "customer_phone",
    "customer_name",
    "created_at",
    "status",
    "courier",
    "awb",
    "pincode",
    "items",
    "total",
    "shipped_at",
]

TARGET_STATUS_COUNTS = {
    "delivered": 600,
    "shipped": 250,
    "packed": 100,
    "returned": 50,
}

COURIERS = ("Delhivery", "BlueDart", "DTDC", "Ecom Express")
COURIER_PREFIXES = {
    "Delhivery": "DL",
    "BlueDart": "BD",
    "DTDC": "DT",
    "Ecom Express": "EE",
}

PRODUCT_CATALOG = (
    ("Cold Brew 6-pack", 540),
    ("Beans 250g", 399),
    ("Instant Coffee", 249),
)
PRODUCT_PRICES = dict(PRODUCT_CATALOG)

# Documented synthetic shipment timestamps for original sample orders
# (original sample CSV has no shipped_at column; original columns remain untouched).
SAMPLE_SHIPPED_AT = {
    "DB10231": "2026-11-21T10:12:00",  # shipped (+24h from created_at)
    "DB10232": "2026-11-22T14:40:00",  # delivered (+24h from created_at)
    "DB10233": "",  # packed -> must be empty
    "DB10234": "2026-11-19T18:22:00",  # returned (+24h from created_at)
}

FIRST_NAMES = (
    "Aarav", "Aditi", "Aditya", "Akash", "Amrita", "Ananya", "Aniket", "Anjali",
    "Arjun", "Aryan", "Bhavna", "Chaitanya", "Deepak", "Deepika", "Dev", "Divya",
    "Farhan", "Gaurav", "Harsh", "Ishaan", "Jhanvi", "Kabir", "Kajal", "Karan",
    "Kavya", "Kiran", "Kriti", "Lakshmi", "Manish", "Mayank", "Meghna", "Mihir",
    "Mohit", "Nandini", "Neha", "Nikhil", "Nisha", "Pallavi", "Pankaj", "Pooja",
    "Pranav", "Priya", "Rahul", "Rajesh", "Rakesh", "Rashmi", "Rhea", "Rishabh",
    "Rohan", "Roshni", "Sagar", "Sahil", "Sakshi", "Sameer", "Sandeep", "Sanjana",
    "Shreya", "Siddharth", "Simran", "Sneha", "Sonal", "Suresh", "Swati", "Tanvi",
    "Tarun", "Uday", "Vaibhav", "Varun", "Vidya", "Vikram", "Vivek", "Yash",
)

LAST_INITIALS = (
    "A", "B", "C", "D", "G", "H", "I", "J", "K", "L", "M", "N", "P", "R", "S",
    "T", "V", "W",
)

INDIAN_PINCODE_PREFIXES = (
    "110",  # Delhi
    "400",  # Mumbai
    "560",  # Bengaluru
    "500",  # Hyderabad
    "600",  # Chennai
    "700",  # Kolkata
    "411",  # Pune
    "380",  # Ahmedabad
    "302",  # Jaipur
    "682",  # Kochi
    "226",  # Lucknow
    "160",  # Chandigarh
)


def load_sample_orders(path: Path = SAMPLES_ORDERS_PATH) -> list[dict[str, str]]:
    """Load the original assignment sample orders without modifying them."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _build_customer_pool(
    rng: random.Random,
    sample_orders: list[dict[str, str]],
    target_count: int = TARGET_CUSTOMERS,
) -> list[dict[str, str]]:
    """Build a pool of unique synthetic customers, preserving sample identities."""
    customers: list[dict[str, str]] = []
    seen_phones: set[str] = set()

    for row in sample_orders:
        phone = row["customer_phone"]
        if phone not in seen_phones:
            seen_phones.add(phone)
            customers.append(
                {
                    "customer_phone": phone,
                    "customer_name": row["customer_name"],
                    "pincode": row["pincode"],
                }
            )

    suffix_num = 100
    while len(customers) < target_count:
        phone = f"98765{suffix_num:05d}"
        suffix_num += 1
        if phone in seen_phones:
            continue
        seen_phones.add(phone)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        prefix = rng.choice(INDIAN_PINCODE_PREFIXES)
        pincode = f"{prefix}{rng.randint(1, 99):03d}"
        customers.append(
            {
                "customer_phone": phone,
                "customer_name": name,
                "pincode": pincode,
            }
        )

    return customers


def _generate_items_and_total(rng: random.Random) -> tuple[str, int]:
    """Generate 1-3 product line items and compute exact order total."""
    num_products = rng.choices([1, 2, 3], weights=[0.65, 0.25, 0.10], k=1)[0]
    chosen = rng.sample(PRODUCT_CATALOG, k=num_products)
    parts: list[str] = []
    total = 0
    for name, price in chosen:
        qty = rng.choices([1, 2, 3, 4], weights=[0.55, 0.28, 0.12, 0.05], k=1)[0]
        parts.append(f"{name} x{qty}")
        total += price * qty
    return ", ".join(parts), total


def _generate_unique_awb(
    rng: random.Random,
    courier: str,
    used_awbs: set[str],
) -> str:
    """Generate a unique non-empty AWB number for a courier."""
    prefix = COURIER_PREFIXES[courier]
    while True:
        awb = f"{prefix}{rng.randint(100000, 999999)}"
        if awb not in used_awbs:
            used_awbs.add(awb)
            return awb


def _compute_timestamps(
    rng: random.Random,
    status: str,
    boundary_spec: str | None = None,
) -> tuple[str, str]:
    """Return (created_at_iso, shipped_at_iso) within the 90-day lookback window."""
    if boundary_spec == "delayed_just_over_7d":
        shipped_dt = REFERENCE_DATE - timedelta(days=7, seconds=1)
        created_dt = shipped_dt - timedelta(hours=12)
        return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")

    if boundary_spec == "exact_7d":
        shipped_dt = REFERENCE_DATE - timedelta(days=7)
        created_dt = shipped_dt - timedelta(hours=8)
        return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")

    if boundary_spec == "recent_just_under_7d":
        shipped_dt = REFERENCE_DATE - timedelta(days=6, hours=23)
        created_dt = shipped_dt - timedelta(hours=6)
        return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")

    if boundary_spec == "same_timestamp_recent":
        shipped_dt = REFERENCE_DATE - timedelta(days=2, hours=4)
        created_dt = shipped_dt
        return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")

    if status == "packed":
        days_ago = rng.uniform(0.05, 14.0)
        created_dt = REFERENCE_DATE - timedelta(days=days_ago)
        created_dt = created_dt.replace(microsecond=0)
        return created_dt.isoformat(timespec="seconds"), ""

    if status == "shipped":
        # Ensure a mix of >7 days delayed and <=7 days recent shipments.
        is_delayed = rng.random() < 0.45
        if is_delayed:
            shipped_days_ago = rng.uniform(7.05, LOOKBACK_DAYS - 2)
        else:
            shipped_days_ago = rng.uniform(0.05, 6.95)
        shipped_dt = (REFERENCE_DATE - timedelta(days=shipped_days_ago)).replace(microsecond=0)
        lag_hours = rng.randint(2, 48)
        created_dt = shipped_dt - timedelta(hours=lag_hours)
        earliest = REFERENCE_DATE - timedelta(days=LOOKBACK_DAYS)
        if created_dt < earliest:
            created_dt = earliest
        return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")

    # delivered or returned
    days_ago = rng.uniform(1.0, LOOKBACK_DAYS)
    created_dt = (REFERENCE_DATE - timedelta(days=days_ago)).replace(microsecond=0)
    lag_hours = rng.randint(2, 48)
    shipped_dt = min(created_dt + timedelta(hours=lag_hours), REFERENCE_DATE)
    return created_dt.isoformat(timespec="seconds"), shipped_dt.isoformat(timespec="seconds")


def generate_orders(
    samples_path: Path = SAMPLES_ORDERS_PATH,
    output_path: Path = GENERATED_ORDERS_PATH,
    seed: int = RANDOM_SEED,
) -> list[dict[str, str]]:
    """Generate 1,000 orders (4 original + 996 synthetic) and write to CSV."""
    rng = random.Random(seed)
    sample_orders = load_sample_orders(samples_path)

    orders: list[dict[str, str]] = []
    used_order_ids: set[str] = set()
    used_awbs: set[str] = set()

    for row in sample_orders:
        order = dict(row)
        order["shipped_at"] = SAMPLE_SHIPPED_AT[row["order_id"]]
        orders.append(order)
        used_order_ids.add(order["order_id"])
        if order["awb"]:
            used_awbs.add(order["awb"])

    customers = _build_customer_pool(rng, sample_orders, TARGET_CUSTOMERS)

    # Ensure every newly generated customer appears at least once.
    sample_phones = {row["customer_phone"] for row in sample_orders}
    new_customers = [c for c in customers if c["customer_phone"] not in sample_phones]
    synthetic_count = TOTAL_ORDERS - len(sample_orders)

    customer_assignments: list[dict[str, str]] = list(new_customers)
    while len(customer_assignments) < synthetic_count:
        customer_assignments.append(rng.choice(customers))
    rng.shuffle(customer_assignments)

    # Build exact remaining status counts.
    sample_status_counts: dict[str, int] = {}
    for row in sample_orders:
        sample_status_counts[row["status"]] = sample_status_counts.get(row["status"], 0) + 1

    statuses: list[str] = []
    for status, target in TARGET_STATUS_COUNTS.items():
        remaining = target - sample_status_counts.get(status, 0)
        statuses.extend([status] * remaining)
    rng.shuffle(statuses)

    # Inject explicit boundary cases onto the first 4 synthetic 'shipped' slots.
    boundary_specs = [
        "delayed_just_over_7d",
        "exact_7d",
        "recent_just_under_7d",
        "same_timestamp_recent",
    ]
    shipped_indices = [idx for idx, st in enumerate(statuses) if st == "shipped"]
    boundary_map = {
        shipped_indices[i]: spec for i, spec in enumerate(boundary_specs)
    }

    next_order_num = 10235
    for idx in range(synthetic_count):
        order_id = f"DB{next_order_num}"
        next_order_num += 1
        while order_id in used_order_ids:
            order_id = f"DB{next_order_num}"
            next_order_num += 1
        used_order_ids.add(order_id)

        customer = customer_assignments[idx]
        status = statuses[idx]
        created_at, shipped_at = _compute_timestamps(
            rng, status, boundary_map.get(idx)
        )

        if status == "packed":
            courier = ""
            awb = ""
        else:
            courier = rng.choice(COURIERS)
            awb = _generate_unique_awb(rng, courier, used_awbs)

        items, total = _generate_items_and_total(rng)

        orders.append(
            {
                "order_id": order_id,
                "customer_phone": customer["customer_phone"],
                "customer_name": customer["customer_name"],
                "created_at": created_at,
                "status": status,
                "courier": courier,
                "awb": awb,
                "pincode": customer["pincode"],
                "items": items,
                "total": str(total),
                "shipped_at": shipped_at,
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=GENERATED_COLUMNS)
        writer.writeheader()
        writer.writerows(orders)

    return orders


def validate_generated_orders(
    samples_path: Path = SAMPLES_ORDERS_PATH,
    generated_path: Path = GENERATED_ORDERS_PATH,
) -> dict[str, object]:
    """Validate all constraints on the generated orders CSV and return summary stats."""
    sample_orders = load_sample_orders(samples_path)
    with generated_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == GENERATED_COLUMNS, f"Unexpected columns: {reader.fieldnames}"
        rows = list(reader)

    assert len(rows) == TOTAL_ORDERS, f"Expected {TOTAL_ORDERS} orders, got {len(rows)}"

    # Preserve original sample column values exactly.
    by_id = {row["order_id"]: row for row in rows}
    assert len(by_id) == TOTAL_ORDERS, "Duplicate order_id detected"

    for sample in sample_orders:
        actual = by_id[sample["order_id"]]
        for key, value in sample.items():
            assert actual[key] == value, f"Sample mismatch on {sample['order_id']}.{key}"

    awbs: set[str] = set()
    customer_names_by_phone: dict[str, set[str]] = {}
    status_counts: dict[str, int] = {}
    courier_counts: dict[str, int] = {}
    total_order_value = 0
    delayed_shipped = 0
    recent_shipped = 0

    item_pattern = re.compile(r"^(.+) x(\d+)$")

    for row in rows:
        status = row["status"]
        assert status in TARGET_STATUS_COUNTS, f"Invalid status: {status}"
        status_counts[status] = status_counts.get(status, 0) + 1

        phone = row["customer_phone"]
        assert len(phone) == 10 and phone.isdigit(), f"Invalid phone: {phone}"
        assert len(row["pincode"]) == 6 and row["pincode"].isdigit(), f"Invalid pincode: {row['pincode']}"
        customer_names_by_phone.setdefault(phone, set()).add(row["customer_name"])

        created_dt = datetime.fromisoformat(row["created_at"])
        assert created_dt <= REFERENCE_DATE, f"Future created_at: {row['created_at']}"

        if status == "packed":
            assert row["courier"] == "", f"Packed order has courier: {row['order_id']}"
            assert row["awb"] == "", f"Packed order has AWB: {row['order_id']}"
            assert row["shipped_at"] == "", f"Packed order has shipped_at: {row['order_id']}"
        else:
            assert row["courier"] in COURIERS, f"Invalid courier: {row['courier']}"
            assert row["awb"] != "", f"Missing AWB for {row['order_id']}"
            assert row["awb"] not in awbs, f"Duplicate AWB: {row['awb']}"
            awbs.add(row["awb"])
            courier_counts[row["courier"]] = courier_counts.get(row["courier"], 0) + 1

            assert row["shipped_at"] != "", f"Missing shipped_at for {row['order_id']}"
            shipped_dt = datetime.fromisoformat(row["shipped_at"])
            assert created_dt <= shipped_dt <= REFERENCE_DATE, (
                f"Invalid timestamp order for {row['order_id']}: "
                f"{row['created_at']} -> {row['shipped_at']}"
            )
            if status == "shipped":
                if (REFERENCE_DATE - shipped_dt) > timedelta(days=7):
                    delayed_shipped += 1
                else:
                    recent_shipped += 1

        # Verify item pricing and order total.
        computed_total = 0
        for part in row["items"].split(", "):
            match = item_pattern.match(part)
            assert match is not None, f"Malformed item '{part}' in {row['order_id']}"
            product_name, qty_str = match.group(1), match.group(2)
            assert product_name in PRODUCT_PRICES, f"Unknown product '{product_name}'"
            computed_total += PRODUCT_PRICES[product_name] * int(qty_str)

        order_total = int(row["total"])
        assert computed_total == order_total, (
            f"Total mismatch for {row['order_id']}: {order_total} != {computed_total}"
        )
        total_order_value += order_total

    assert status_counts == TARGET_STATUS_COUNTS, f"Status mismatch: {status_counts}"
    for phone, names in customer_names_by_phone.items():
        assert len(names) == 1, f"Inconsistent names for phone {phone}: {names}"

    assert delayed_shipped > 0 and recent_shipped > 0, (
        "Must contain both delayed (>7d) and recent (<=7d) shipped orders"
    )

    return {
        "total_orders": len(rows),
        "unique_customers": len(customer_names_by_phone),
        "status_distribution": status_counts,
        "courier_distribution": courier_counts,
        "total_order_value_inr": total_order_value,
        "delayed_shipped_gt_7d": delayed_shipped,
        "recent_shipped_le_7d": recent_shipped,
        "csv_size_bytes": generated_path.stat().st_size,
    }


def main() -> None:
    generate_orders()
    stats = validate_generated_orders()
    print("Orders generation and validation succeeded:")
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
