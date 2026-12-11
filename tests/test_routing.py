"""Unit tests for deterministic order-status routing in routing.py."""

import pytest

import routing


@pytest.mark.parametrize(
    "question",
    [
        "Where is my order?",
        "Where is my package?",
        "Track my order.",
        "Has my order been shipped?",
        "What is the status of my parcel?",
        "Mera order kahan hai?",
        "Mera parcel kab aayega?",
        "Mera order ship hua kya?",
        "Order tracking status please",
    ],
)
def test_is_order_status_query_positive_english_and_hinglish(question: str) -> None:
    """Verify straightforward English and Hinglish order-status queries return True."""
    assert routing.is_order_status_query(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "",
        "   ",
        # Medical & mixed medical queries
        "Is it safe to drink cold brew during pregnancy?",
        "Where is my order and is coffee safe with blood pressure medication?",
        "Mera parcel kab aayega aur kya diabetes mein cold brew peena safe hai?",
        # Refunds & cancellations
        "How long will my approved refund take?",
        "I want to cancel my order.",
        "Order cancel karne par paisa wapas kab tak aayega?",
        # Damaged / leaking / missing items
        "My coffee bottle arrived leaking! This is ridiculous. What should I do?",
        "My package arrived damaged with missing items.",
        # General shipping policy & delivery charges
        "How long does shipping take?",
        "How many days does delivery take?",
        "₹800 ke order par delivery charge kitna lagega?",
        "What is the shipping fee for an order under ₹999?",
        # Mixed intent / other topics
        "Track my order and tell me how to store cold brew.",
        "Where is my order and can I apply two discount codes?",
        # Unrelated
        "Who won the IPL?",
    ],
)
def test_is_order_status_query_negative_and_exclusions(question: str) -> None:
    """Verify medical, refund, cancel, damaged, shipping-policy, and mixed queries return False."""
    assert routing.is_order_status_query(question) is False


def test_get_order_status_reply_english_and_hinglish() -> None:
    """Verify English and Hinglish replies ask for order number and offer support handoff."""
    en_reply = routing.get_order_status_reply("Where is my package?")
    assert "order number" in en_reply.lower()
    assert "support" in en_reply.lower()
    # Must not claim to have checked an order or completed a handoff
    assert "checked your order" not in en_reply.lower()
    assert "connected you" not in en_reply.lower()

    hi_reply = routing.get_order_status_reply("Mera parcel kab aayega?")
    assert "order number" in hi_reply.lower()
    assert "support" in hi_reply.lower()
    assert "kripya" in hi_reply.lower()


def test_get_order_status_reply_does_not_echo_or_persist_order_details() -> None:
    """Verify personal order numbers in input are not extracted or echoed back."""
    reply = routing.get_order_status_reply("Track my order DB-987654")
    assert "DB-987654" not in reply
    assert "order number" in reply.lower()
