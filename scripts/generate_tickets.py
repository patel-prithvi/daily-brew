"""Reproducible synthetic support ticket generator for Daily Brew Part C.

Generates 200 total support tickets (2 original assignment samples + 198
synthetic tickets) in ``data/generated/tickets.csv`` using Python's built-in
modules and ``random.Random(42)``.
"""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
import random

RANDOM_SEED = 42
REFERENCE_DATE = datetime(2026, 12, 11, 8, 0, 0)
TOTAL_TICKETS = 200
TARGET_OPEN_TICKETS = 120
TARGET_CLOSED_TICKETS = 80
MIN_MULTI_OPEN_CUSTOMERS = 20

SAMPLES_TICKETS_PATH = Path("data/samples/tickets.csv")
GENERATED_ORDERS_PATH = Path("data/generated/orders.csv")
GENERATED_TICKETS_PATH = Path("data/generated/tickets.csv")

TICKET_COLUMNS = [
    "ticket_id",
    "customer_phone",
    "created_at",
    "channel",
    "message",
    "status",
]

CHANNELS = ("whatsapp", "email", "web")
CHANNEL_WEIGHTS = (0.50, 0.30, 0.20)
VALID_ORDER_STATUSES = ("packed", "shipped", "delivered", "returned")

PACKED_TEMPLATES = (
    "Hi, my order {order_id} is still showing as packed. When will it be dispatched?",
    "Mera order {order_id} abhi tak packed hi hai, kab ship hoga?",
    "Please cancel my order {order_id} before dispatch if possible.",
    "Order {order_id} cancel karna hai, abhi tak ship nahi hua hai.",
    "Hello! Could you share an update on when order {order_id} will leave your warehouse?",
)

SHIPPED_RECENT_TEMPLATES = (
    "Where is my order {order_id}? Looking forward to receiving it.",
    "Mera parcel {order_id} kab tak aayega?",
    "Hi, could you share the tracking link for order {order_id} via {courier}?",
    "Order {order_id} {courier} se ship hua hai, tracking update kahan dekh sakte hain?",
    "Just checking the delivery ETA for my order {order_id} (AWB {awb}).",
)

SHIPPED_DELAYED_TEMPLATES = (
    "Order {order_id} shipped over a week ago via {courier} ({awb}) and still hasn't arrived! This is ridiculous.",
    "Bhai {order_id} ko ship hue 7 din se zyada ho gaye, abhi tak delivery nahi hui!",
    "My shipment {order_id} (AWB {awb}) has been stuck in transit for days. Please escalate!",
    "Why is {order_id} taking so long? If it's lost with {courier}, please issue a refund.",
    "Order {order_id} kab pahunchega? Bahut late ho gaya hai!",
)

DELIVERED_TEMPLATES = (
    "Tracking says {order_id} is delivered, but I never received my package!",
    "Order {order_id} delivered dikha raha hai par mujhe coffee nahi mili!",
    "My coffee bottle in order {order_id} arrived leaking everywhere! Very disappointed.",
    "Received {order_id} with a damaged and leaking bottle. I have photos—please help.",
    "I received the wrong items in order {order_id}. Can you arrange a replacement?",
    "Order {order_id} mein galat product aa gaya hai, please check.",
    "I already reported a damaged item in {order_id}; when will my refund be processed?",
)

RETURNED_TEMPLATES = (
    "My order {order_id} was marked returned. When will I get my refund?",
    "Mera order {order_id} return ho gaya hai, paisa wapas kab tak aayega?",
    "Why was {order_id} returned without attempting delivery? Please refund asap.",
    "Checking on the refund status for my returned order {order_id}.",
)


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    """Load rows from a UTF-8 CSV file."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _group_orders_by_customer(
    orders: list[dict[str, str]],
) -> dict[str, list[dict[str, str]]]:
    """Group orders by customer_phone sorted chronologically."""
    grouped: dict[str, list[dict[str, str]]] = {}
    for order in orders:
        grouped.setdefault(order["customer_phone"], []).append(order)
    for phone in grouped:
        grouped[phone].sort(key=lambda o: o["created_at"])
    return grouped


def _pick_ticket_timestamp(
    rng: random.Random,
    target_order: dict[str, str],
) -> datetime:
    """Pick a valid ticket timestamp >= order/shipment time and <= REFERENCE_DATE."""
    anchor_str = target_order["shipped_at"] or target_order["created_at"]
    anchor_dt = datetime.fromisoformat(anchor_str)
    if anchor_dt >= REFERENCE_DATE:
        return REFERENCE_DATE

    available_seconds = int((REFERENCE_DATE - anchor_dt).total_seconds())
    if available_seconds <= 60:
        return REFERENCE_DATE

    # Prefer realistic offsets while staying strictly within [anchor_dt, REFERENCE_DATE].
    max_offset = min(available_seconds, 14 * 86400)
    min_offset = min(300, max_offset)
    offset = rng.randint(min_offset, max_offset)
    return (anchor_dt + timedelta(seconds=offset)).replace(microsecond=0)


def _format_message(
    rng: random.Random,
    target_order: dict[str, str],
    ticket_dt: datetime,
) -> str:
    """Generate a realistic message consistent with the target order's status."""
    status = target_order["status"]
    if status == "packed":
        template = rng.choice(PACKED_TEMPLATES)
    elif status == "shipped":
        shipped_dt = datetime.fromisoformat(target_order["shipped_at"])
        is_delayed = (ticket_dt - shipped_dt) > timedelta(days=7)
        pool = SHIPPED_DELAYED_TEMPLATES if is_delayed else SHIPPED_RECENT_TEMPLATES
        template = rng.choice(pool)
    elif status == "delivered":
        template = rng.choice(DELIVERED_TEMPLATES)
    elif status == "returned":
        template = rng.choice(RETURNED_TEMPLATES)
    else:
        raise ValueError(f"Unsupported order status: {status}")

    return template.format(
        order_id=target_order["order_id"],
        courier=target_order["courier"] or "courier",
        awb=target_order["awb"] or "N/A",
    )


def generate_tickets(
    samples_path: Path = SAMPLES_TICKETS_PATH,
    orders_path: Path = GENERATED_ORDERS_PATH,
    output_path: Path = GENERATED_TICKETS_PATH,
    seed: int = RANDOM_SEED,
) -> list[dict[str, str]]:
    """Generate 200 tickets (2 original + 198 synthetic) and write to CSV."""
    rng = random.Random(seed)
    sample_tickets = load_csv_rows(samples_path)
    orders = load_csv_rows(orders_path)
    orders_by_phone = _group_orders_by_customer(orders)

    tickets: list[dict[str, str]] = [dict(row) for row in sample_tickets]
    used_ids = {row["ticket_id"] for row in tickets}

    # Partition customers by their latest order status.
    customers_by_latest_status: dict[str, list[str]] = {
        status: [] for status in VALID_ORDER_STATUSES
    }
    delayed_shipped_phones: list[str] = []
    recent_shipped_phones: list[str] = []

    for phone, cust_orders in sorted(orders_by_phone.items()):
        latest = cust_orders[-1]
        customers_by_latest_status[latest["status"]].append(phone)
        if latest["status"] == "shipped":
            shipped_dt = datetime.fromisoformat(latest["shipped_at"])
            if (REFERENCE_DATE - shipped_dt) > timedelta(days=7):
                delayed_shipped_phones.append(phone)
            else:
                recent_shipped_phones.append(phone)

    # Plan open ticket assignments:
    # 1) Ensure >= 20 distinct customers have >= 2 open tickets.
    # 2) Ensure open tickets cover all 4 latest-order statuses + delayed/recent shipped.
    sample_open_phones = [
        t["customer_phone"] for t in sample_tickets if t["status"] == "open"
    ]
    open_needed = TARGET_OPEN_TICKETS - len(sample_open_phones)
    closed_needed = TARGET_CLOSED_TICKETS - sum(
        1 for t in sample_tickets if t["status"] == "closed"
    )

    multi_open_phones: list[str] = []
    seen_multi: set[str] = set()

    # Include sample open customer 9876500011 and add 24 more across all latest statuses.
    for phone in sample_open_phones:
        if phone not in seen_multi:
            multi_open_phones.append(phone)
            seen_multi.add(phone)

    # Pick representatives from each latest-order status bucket (including delayed & recent shipped).
    seed_buckets = [
        delayed_shipped_phones[:4],
        recent_shipped_phones[:4],
        customers_by_latest_status["packed"][:6],
        customers_by_latest_status["delivered"][:6],
        customers_by_latest_status["returned"][:6],
    ]
    for bucket in seed_buckets:
        for phone in bucket:
            if phone not in seen_multi and len(multi_open_phones) < 25:
                multi_open_phones.append(phone)
                seen_multi.add(phone)

    open_phone_plan: list[str] = []
    for phone in multi_open_phones:
        # Sample open customers already have 1 open ticket; add 1-2 more.
        existing_open = sample_open_phones.count(phone)
        needed_for_multi = max(2 - existing_open, 0)
        extra = 1 if rng.random() < 0.25 else 0
        open_phone_plan.extend([phone] * (needed_for_multi + extra))

    all_phones = sorted(orders_by_phone.keys())
    while len(open_phone_plan) < open_needed:
        open_phone_plan.append(rng.choice(all_phones))
    open_phone_plan = open_phone_plan[:open_needed]

    closed_phone_plan = [rng.choice(all_phones) for _ in range(closed_needed)]

    planned_entries: list[tuple[str, str]] = [
        (phone, "open") for phone in open_phone_plan
    ] + [(phone, "closed") for phone in closed_phone_plan]
    rng.shuffle(planned_entries)

    next_ticket_num = 503
    for phone, status in planned_entries:
        ticket_id = f"T{next_ticket_num}"
        next_ticket_num += 1
        while ticket_id in used_ids:
            ticket_id = f"T{next_ticket_num}"
            next_ticket_num += 1
        used_ids.add(ticket_id)

        cust_orders = orders_by_phone[phone]
        # For open tickets, prefer the latest order to keep status coverage crisp.
        target_order = cust_orders[-1] if status == "open" else rng.choice(cust_orders)

        ticket_dt = _pick_ticket_timestamp(rng, target_order)
        channel = rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0]
        message = _format_message(rng, target_order, ticket_dt)

        tickets.append(
            {
                "ticket_id": ticket_id,
                "customer_phone": phone,
                "created_at": ticket_dt.isoformat(timespec="seconds"),
                "channel": channel,
                "message": message,
                "status": status,
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=TICKET_COLUMNS)
        writer.writeheader()
        writer.writerows(tickets)

    return tickets


def validate_generated_tickets(
    samples_path: Path = SAMPLES_TICKETS_PATH,
    orders_path: Path = GENERATED_ORDERS_PATH,
    tickets_path: Path = GENERATED_TICKETS_PATH,
) -> dict[str, object]:
    """Validate all constraints on generated tickets CSV and return summary stats."""
    sample_tickets = load_csv_rows(samples_path)
    orders = load_csv_rows(orders_path)
    orders_by_phone = _group_orders_by_customer(orders)

    with tickets_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == TICKET_COLUMNS, f"Unexpected columns: {reader.fieldnames}"
        rows = list(reader)

    assert len(rows) == TOTAL_TICKETS, f"Expected {TOTAL_TICKETS} tickets, got {len(rows)}"

    by_id = {row["ticket_id"]: row for row in rows}
    assert len(by_id) == TOTAL_TICKETS, "Duplicate ticket_id detected"

    for sample in sample_tickets:
        actual = by_id[sample["ticket_id"]]
        assert actual == sample, f"Sample ticket modified: {sample['ticket_id']}"

    status_counts = {"open": 0, "closed": 0}
    channel_counts: dict[str, int] = {}
    open_count_by_phone: dict[str, int] = {}
    unique_customers: set[str] = set()
    latest_status_open_coverage: dict[str, int] = {
        status: 0 for status in VALID_ORDER_STATUSES
    }

    for row in rows:
        phone = row["customer_phone"]
        assert phone in orders_by_phone, f"Unknown customer_phone: {phone}"
        unique_customers.add(phone)

        status = row["status"]
        assert status in status_counts, f"Invalid ticket status: {status}"
        status_counts[status] += 1

        channel = row["channel"]
        assert channel in CHANNELS, f"Invalid channel: {channel}"
        channel_counts[channel] = channel_counts.get(channel, 0) + 1

        assert row["message"].strip() != "", f"Empty message on {row['ticket_id']}"

        ticket_dt = datetime.fromisoformat(row["created_at"])
        first_order_dt = datetime.fromisoformat(orders_by_phone[phone][0]["created_at"])
        assert first_order_dt <= ticket_dt <= REFERENCE_DATE, (
            f"Invalid ticket timestamp for {row['ticket_id']}: {row['created_at']}"
        )

        if status == "open":
            open_count_by_phone[phone] = open_count_by_phone.get(phone, 0) + 1
            latest_status = orders_by_phone[phone][-1]["status"]
            latest_status_open_coverage[latest_status] += 1

    assert status_counts["open"] == TARGET_OPEN_TICKETS, status_counts
    assert status_counts["closed"] == TARGET_CLOSED_TICKETS, status_counts

    multi_open_customers = sum(1 for c in open_count_by_phone.values() if c > 1)
    assert multi_open_customers >= MIN_MULTI_OPEN_CUSTOMERS, (
        f"Expected >= {MIN_MULTI_OPEN_CUSTOMERS} multi-open customers, got {multi_open_customers}"
    )

    for order_status, count in latest_status_open_coverage.items():
        assert count > 0, f"Missing open ticket coverage for latest order status '{order_status}'"

    return {
        "total_tickets": len(rows),
        "open_tickets": status_counts["open"],
        "closed_tickets": status_counts["closed"],
        "unique_customers_with_tickets": len(unique_customers),
        "customers_with_multiple_open_tickets": multi_open_customers,
        "channel_distribution": channel_counts,
        "latest_order_status_open_coverage": latest_status_open_coverage,
        "csv_size_bytes": tickets_path.stat().st_size,
    }


def main() -> None:
    generate_tickets()
    stats = validate_generated_tickets()
    print("Tickets generation and validation succeeded:")
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
