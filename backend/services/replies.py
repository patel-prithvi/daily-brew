"""Deterministic, zero-LLM suggested reply generation for support tickets."""

from __future__ import annotations

import re
from typing import Any

_ORDER_ID_RE = re.compile(r"\bDB\d{4,}\b", re.IGNORECASE)

_FRUSTRATED_KEYWORDS = (
    "angry",
    "upset",
    "frustrated",
    "unacceptable",
    "worst",
    "terrible",
    "ridiculous",
    "pathetic",
    "disappointed",
    "annoyed",
    "useless",
    "fed up",
    "horrible",
    "still waiting",
)

_REFUND_KEYWORDS = (
    "refund",
    "money back",
    "paisa",
    "paise",
    "reimburse",
    "chargeback",
)

_DAMAGED_KEYWORDS = (
    "damaged",
    "damage",
    "leaking",
    "leak",
    "leaked",
    "broken",
    "cracked",
    "spilled",
    "spoiled",
    "torn",
    "dented",
    "defective",
)

_NON_DELIVERY_KEYWORDS = (
    "not received",
    "haven't received",
    "have not received",
    "didn't receive",
    "did not receive",
    "not delivered",
    "never arrived",
    "never received",
    "missing",
    "hasn't arrived",
    "has not arrived",
    "not yet delivered",
)


def _format_shipment_info(order: dict[str, Any]) -> str:
    """Format available courier and AWB without ever emitting None/null."""
    courier = (order.get("courier") or "").strip()
    awb = (order.get("awb") or "").strip()
    if courier and awb:
        return f" via {courier} (AWB: {awb})"
    if courier:
        return f" via {courier}"
    if awb:
        return f" (AWB: {awb})"
    return ""


def _has_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in text for keyword in keywords)


def generate_suggested_reply(
    customer_name: str | None,
    ticket_message: str,
    latest_order: dict[str, Any] | None,
) -> str:
    """Generate a concise, grounded, deterministic reply for a support ticket."""
    name = customer_name.strip() if customer_name and customer_name.strip() else "there"
    msg_lower = (ticket_message or "").lower()

    is_frustrated = _has_any(msg_lower, _FRUSTRATED_KEYWORDS)
    is_refund = _has_any(msg_lower, _REFUND_KEYWORDS)
    is_damaged = _has_any(msg_lower, _DAMAGED_KEYWORDS)
    is_non_delivery = _has_any(msg_lower, _NON_DELIVERY_KEYWORDS)

    referenced_ids = [match.upper() for match in _ORDER_ID_RE.findall(ticket_message or "")]
    latest_order_id = (
        str(latest_order["order_id"]).strip().upper()
        if latest_order and latest_order.get("order_id")
        else None
    )

    # Opening greeting + empathy if customer is upset or reporting an issue.
    if is_frustrated or is_damaged or is_non_delivery:
        parts = [f"Hi {name}, thank you for reaching out, and we sincerely apologize for the inconvenience."]
    else:
        parts = [f"Hi {name}, thank you for reaching out to Daily Brew Support."]

    # If the ticket explicitly references a different order ID, do not treat latest_order as the subject.
    if referenced_ids and (latest_order_id is None or latest_order_id not in referenced_ids):
        ref_id = referenced_ids[0]
        parts.append(
            f"We see you referenced order {ref_id} in your message. "
            f"Could you please confirm any additional details for order {ref_id} so our support team can review it specifically for you?"
        )
    elif latest_order is None:
        parts.append(
            "We could not locate an order on your profile yet. "
            "Could you please share your order ID and any relevant details so our support team can look into this for you?"
        )
    else:
        order_id = str(latest_order.get("order_id") or "").strip()
        status = str(latest_order.get("status") or "").strip().lower()
        is_delayed = bool(latest_order.get("is_delayed"))
        shipment_info = _format_shipment_info(latest_order)

        if status == "packed":
            parts.append(
                f"Your latest order {order_id} is currently packed and awaiting shipment."
            )
        elif status == "shipped" and is_delayed:
            parts.append(
                f"We apologize for the delay with your latest order {order_id}, which was shipped{shipment_info} and has been in transit longer than usual. "
                "Our support team can investigate this shipment further with the courier for you."
            )
        elif status == "shipped":
            parts.append(
                f"Your latest order {order_id} has been shipped{shipment_info}."
            )
        elif status == "delivered":
            if is_non_delivery:
                parts.append(
                    f"Our records currently show your latest order {order_id} as delivered{shipment_info}. "
                    "Since you have not received it, we take this seriously and our support team can investigate the delivery with the courier."
                )
            else:
                parts.append(
                    f"Our records show your latest order {order_id} as delivered{shipment_info}."
                )
        elif status == "returned":
            parts.append(
                f"Our records show your latest order {order_id} with a returned status. "
                "Our support team would be glad to review the available next steps with you."
            )
        else:
            parts.append(
                f"Our records show your latest order {order_id} with status '{status}'."
            )

    if is_damaged:
        parts.append(
            "Please share photos of the damaged item and packaging so our support team can review the issue and assist you."
        )
    elif is_refund:
        parts.append(
            "Our support team can review your refund request and share the available next steps."
        )

    return " ".join(parts)
