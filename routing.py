"""Deterministic order-status routing for Brew Buddy."""

from __future__ import annotations

import re

from retrieval import is_medical_query

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Exclusions: queries containing any of these terms must NOT bypass the LLM.
_EXCLUDED_TERMS: frozenset[str] = frozenset(
    {
        # Refunds & cancellations
        "refund",
        "refunds",
        "cancel",
        "cancellation",
        "cancelled",
        "canceled",
        "money",
        "paisa",
        "paise",
        "wapas",
        # Damaged, leaking, or missing items
        "damaged",
        "damage",
        "leaking",
        "leak",
        "leaked",
        "broken",
        "cracked",
        "spilled",
        "missing",
        "incorrect",
        "wrong",
        "kharab",
        "toota",
        "photo",
        "photos",
        "photographs",
        "picture",
        "pictures",
        # Shipping charges & pricing
        "charge",
        "charges",
        "fee",
        "fees",
        "cost",
        "costs",
        "price",
        "priced",
        "mrp",
        "free",
        "kitna",
        "kitni",
        "kitne",
        "lagega",
        "lagta",
        "keemat",
        "kimat",
        "rupees",
        "rs",
        # Discounts & other KB topics (prevent mixed-intent bypass)
        "discount",
        "promo",
        "promotional",
        "coupon",
        "voucher",
        "code",
        "codes",
        "brew",
        "brewing",
        "recipe",
        "prepare",
        "storage",
        "store",
        "rakhna",
        "caffeine",
        "beans",
        "instant",
        "bottle",
        "pack",
        "jar",
        "decaf",
        "decaffeinated",
    }
)

# Order/shipment nouns and tracking/status indicators.
_ORDER_NOUNS: frozenset[str] = frozenset(
    {"order", "package", "parcel", "shipment", "delivery"}
)
_STATUS_CUES: frozenset[str] = frozenset(
    {
        "where",
        "track",
        "tracking",
        "status",
        "shipped",
        "dispatched",
        "arrive",
        "arriving",
        "reach",
        "kahan",
        "kab",
        "aayega",
        "pahunchega",
        "pahuncha",
        "hua",
    }
)
_PERSONAL_ORDER_CUES: frozenset[str] = frozenset({"my", "mera", "meri", "mere"})

_CONJUNCTIONS: frozenset[str] = frozenset({"and", "also", "aur", "bhi", "plus", "besides"})
_ALLOWED_ORDER_STATUS_WORDS: frozenset[str] = (
    _ORDER_NOUNS
    | _STATUS_CUES
    | _PERSONAL_ORDER_CUES
    | {
        "is",
        "was",
        "has",
        "have",
        "been",
        "will",
        "when",
        "what",
        "the",
        "of",
        "it",
        "yet",
        "still",
        "already",
        "now",
        "today",
        "please",
        "pls",
        "kindly",
        "tell",
        "me",
        "check",
        "update",
        "details",
        "info",
        "hai",
        "kya",
        "batao",
        "bataye",
        "karo",
        "kare",
        "tak",
        "kaise",
        "mera",
    }
)

_HINGLISH_MARKERS: frozenset[str] = frozenset(
    {
        "mera",
        "meri",
        "mere",
        "kahan",
        "kab",
        "aayega",
        "pahunchega",
        "pahuncha",
        "hua",
        "kya",
        "hai",
        "batao",
        "karo",
        "kare",
        "kaise",
        "tak",
    }
)

_ENGLISH_REPLY = (
    "I would be happy to help with your order status! Please share your order "
    "number, and I can offer a handoff to our support team to check it for you."
)

_HINGLISH_REPLY = (
    "Main aapke order status mein madad karne ke liye khush hoon! Kripya apna "
    "order number share karein, aur main aapko humari support team se connect "
    "karne ki suvidha de sakta hoon."
)


def is_order_status_query(question: str) -> bool:
    """Return True only for straightforward English/Hinglish order-status queries.

    Medical safety takes priority via is_medical_query(). Refunds,
    cancellations, damaged/missing items, delivery charges, general shipping
    policy questions, and mixed-intent queries return False so the LLM handles them.
    """
    if not isinstance(question, str) or not question.strip():
        return False

    if question.count("?") > 1:
        return False

    if is_medical_query(question):
        return False

    tokens = _TOKEN_RE.findall(question.lower())
    if not tokens:
        return False

    token_set = set(tokens)

    if token_set & _EXCLUDED_TERMS:
        return False

    if token_set & _CONJUNCTIONS:
        # Reject multi-clause / mixed-intent queries that introduce non-order-status words.
        extra_words = token_set - _ALLOWED_ORDER_STATUS_WORDS - _CONJUNCTIONS
        if extra_words:
            return False

    has_order_noun = bool(token_set & _ORDER_NOUNS)
    has_status_cue = bool(token_set & _STATUS_CUES)
    if not (has_order_noun and has_status_cue):
        return False

    # Distinguish personal/specific tracking requests from general shipping policy
    # questions (e.g., "How long does delivery take?").
    has_personal_or_tracking = bool(
        token_set & (_PERSONAL_ORDER_CUES | {"track", "tracking", "status"})
    )
    if not has_personal_or_tracking:
        return False

    return True


def get_order_status_reply(question: str) -> str:
    """Return a deterministic, friendly order-status reply in English or Hinglish.

    Does not claim to have checked an order, contacted support, or completed a
    handoff, and does not extract or store any personal order details.
    """
    tokens = set(_TOKEN_RE.findall(question.lower())) if isinstance(question, str) else set()
    if tokens & _HINGLISH_MARKERS:
        return _HINGLISH_REPLY
    return _ENGLISH_REPLY
