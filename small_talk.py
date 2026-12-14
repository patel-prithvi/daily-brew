"""Deterministic small-talk, support confirmation, and demo support handoff."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from retrieval import is_medical_query

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")

_HINGLISH_MARKERS: frozenset[str] = frozenset(
    {
        "namaste",
        "namaskar",
        "aap",
        "aapka",
        "tum",
        "kaun",
        "kya",
        "kar",
        "sakte",
        "ho",
        "dhanyavaad",
        "dhanyawad",
        "shukriya",
        "haan",
        "han",
        "nahi",
        "mujhe",
        "se",
        "baat",
        "karni",
        "hai",
        "karo",
        "aaj",
        "kesa",
        "kaisa",
        "mausam",
    }
)

_GREETINGS: frozenset[str] = frozenset(
    {
        "hi",
        "hii",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "namaste",
        "namaskar",
    }
)

_IDENTITY_PHRASES: frozenset[str] = frozenset(
    {
        "what is your name",
        "whats your name",
        "who are you",
        "are you an ai",
        "are you a bot",
        "are you a human",
        "aapka naam kya hai",
        "tumhara naam kya hai",
        "tum kaun ho",
        "aap kaun ho",
    }
)

_CAPABILITY_PHRASES: frozenset[str] = frozenset(
    {
        "what can you do",
        "how can you help",
        "how can you help me",
        "what do you do",
        "aap kya kar sakte ho",
        "tum kya kar sakte ho",
        "aap kaise madad kar sakte ho",
    }
)

_ACKNOWLEDGEMENTS: frozenset[str] = frozenset(
    {
        "thanks",
        "thank you",
        "thank u",
        "ty",
        "dhanyavaad",
        "dhanyawad",
        "shukriya",
    }
)

_FAREWELLS: frozenset[str] = frozenset(
    {
        "bye",
        "goodbye",
        "see you",
        "see ya",
        "alvida",
    }
)

_GENERIC_CONFIRMATIONS: frozenset[str] = frozenset(
    {
        "yes",
        "yeah",
        "yep",
        "sure",
        "okay",
        "ok",
        "yes please",
        "please",
        "haan",
        "han",
        "haan please",
        "han please",
    }
)

_EXPLICIT_CONFIRMATIONS: frozenset[str] = frozenset(
    {
        "connect me",
        "connect me to support",
        "connect to support",
        "connect to support team",
        "connect to the support team",
        "connect me to support team",
        "connect me to the support team",
        "connect with support",
        "connect with support team",
        "connect with the support team",
        "support se connect karo",
        "mujhe support se connect karo",
        "connect to support",
    }
)

_REJECTIONS: frozenset[str] = frozenset(
    {
        "no",
        "nope",
        "no thanks",
        "no thank you",
        "not now",
        "nahi",
        "nahi chahiye",
        "no need",
    }
)

_EXPLICIT_SUPPORT_PHRASES: tuple[str, ...] = (
    "talk to customer support",
    "speak to customer support",
    "talk to support",
    "speak to support",
    "connect me to a human",
    "speak to a human",
    "talk to a human",
    "speak to an agent",
    "help from your support team",
    "help from support team",
    "talk to your support team",
    "contact customer support",
    "contact support",
    "customer support please",
    "support team please",
    "connect to support team",
    "connect to the support team",
    "connect me to support team",
    "connect me to the support team",
    "connect me to support",
    "connect with support",
    "connect with support team",
    "mujhe support team se baat karni hai",
    "support team se baat karni hai",
    "support team se baat",
    "mujhe support se connect karo",
)

_POLICY_QUESTION_CUES: tuple[str, ...] = (
    "when ",
    "why ",
    "what happens",
    "within ",
    "hours",
    "damaged",
    "leaking",
    "refund policy",
)


def _is_direct_support_request(norm: str) -> bool:
    if any(cue in norm for cue in _POLICY_QUESTION_CUES):
        return False
    if norm in _EXPLICIT_CONFIRMATIONS:
        return True
    return any(phrase in norm for phrase in _EXPLICIT_SUPPORT_PHRASES)


_SUPPORT_OFFER_PHRASES: tuple[str, ...] = (
    "connect you with our support",
    "connect you to support",
    "connect you with support",
    "hand over to the support",
    "help from our support team",
    "would you like me to connect you",
    "offer a handoff to our support",
)

# Everyday clearly out-of-scope topics (weather, jokes, politics, etc.)
# Kept conservative so coffee, products, orders, and existing eval questions are unaffected.
_OFF_TOPIC_TERMS: frozenset[str] = frozenset(
    {
        "weather",
        "mausam",
        "temperature",
        "rain",
        "forecast",
        "joke",
        "jokes",
        "shayari",
        "movie",
        "movies",
        "song",
        "songs",
        "politics",
        "election",
        "bitcoin",
        "crypto",
        "stock",
        "stocks",
    }
)

_DOMAIN_TERMS: frozenset[str] = frozenset(
    {
        "coffee",
        "brew",
        "daily brew",
        "cold brew",
        "beans",
        "instant",
        "caffeine",
        "order",
        "delivery",
        "shipping",
        "refund",
        "cancel",
        "price",
        "mrp",
        "support",
        "bottle",
        "jar",
        "pack",
    }
)


def _normalize(text: str) -> str:
    cleaned = _PUNCT_RE.sub(" ", (text or "").lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def _is_hinglish(normalized: str) -> bool:
    tokens = set(normalized.split())
    return bool(tokens & _HINGLISH_MARKERS)


def _offers_support_text(text: str) -> bool:
    lower = (text or "").lower()
    return any(phrase in lower for phrase in _SUPPORT_OFFER_PHRASES)


@dataclass(frozen=True)
class DeterministicTurnResult:
    """Result from deterministic small-talk or support handoff handling."""

    route: str
    answer: str
    action_meta: dict[str, Any] | None = None


def match_small_talk(question: str) -> DeterministicTurnResult | None:
    """Strictly match standalone greetings, identity, capabilities, thanks, farewells, or everyday off-topic."""
    if is_medical_query(question):
        return None

    norm = _normalize(question)
    if not norm:
        return None

    hinglish = _is_hinglish(norm)
    tokens = set(norm.split())

    if norm in _GREETINGS:
        answer = (
            "Namaste! Main Brew Buddy hoon, Daily Brew ka AI coffee companion. "
            "Main brewing, storage, products aur order guidance mein aapki madad kar sakta hoon."
            if hinglish
            else "Hello! I'm Brew Buddy, Daily Brew's AI coffee companion. "
            "How can I help you with our coffee, brewing tips, or order guidance today?"
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    if norm in _IDENTITY_PHRASES:
        answer = (
            "Mera naam Brew Buddy hai — main Daily Brew ka AI coffee companion hoon."
            if hinglish
            else "I'm Brew Buddy, Daily Brew's AI coffee companion."
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    if norm in _CAPABILITY_PHRASES:
        answer = (
            "Main Daily Brew ke products, brewing methods, storage guidelines, caffeine details "
            "aur order-related support guidance mein madad kar sakta hoon."
            if hinglish
            else "I can help with Daily Brew product details, brewing methods, storage guidelines, "
            "caffeine information, and order-related support guidance."
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    if norm in _ACKNOWLEDGEMENTS:
        answer = (
            "Aapka swagat hai! Agar koi aur sawaal ho toh zaroor poochhein."
            if hinglish
            else "You're welcome! Let me know if there's anything else I can help you with."
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    if norm in _FAREWELLS:
        answer = (
            "Alvida! Daily Brew ke saath aapka din shubh ho."
            if hinglish
            else "Goodbye! Enjoy your Daily Brew coffee."
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    # Clearly unrelated everyday topics (e.g., weather, jokes) — do not offer support escalation.
    if (tokens & _OFF_TOPIC_TERMS) and not (tokens & _DOMAIN_TERMS) and "daily brew" not in norm:
        answer = (
            "Main Daily Brew ka coffee assistant hoon — main coffee, products, brewing, storage aur "
            "order-related madad ke liye hoon. Aap mujhse Daily Brew ke baare mein koi bhi sawaal poochh sakte hain!"
            if hinglish
            else "I'm Brew Buddy, Daily Brew's coffee assistant—I specialize in Daily Brew coffee, "
            "products, brewing, storage, and order-related assistance. Feel free to ask me anything about Daily Brew!"
        )
        return DeterministicTurnResult(route="small_talk", answer=answer)

    return None


def _has_pending_support_offer(history: list[dict[str, Any]] | None) -> bool:
    """Return True only if the most recent assistant turn has an unresolved support offer."""
    if not history:
        return False

    for msg in reversed(history):
        if not isinstance(msg, dict):
            continue
        if msg.get("role") != "assistant":
            continue

        meta = msg.get("action_meta")
        if isinstance(meta, dict):
            if meta.get("support_accepted") or meta.get("support_rejected"):
                return False
            if meta.get("pending_support_offer") is True:
                return True
            if meta.get("pending_support_offer") is False:
                return False

        return _offers_support_text(str(msg.get("text") or ""))

    return False


def _find_recent_customer_issue(history: list[dict[str, Any]] | None) -> str | None:
    """Find the most recent substantive user question/issue in history."""
    if not history:
        return None

    for msg in reversed(history):
        if not isinstance(msg, dict) or msg.get("role") != "user":
            continue
        text = str(msg.get("text") or "").strip()
        if not text:
            continue
        norm = _normalize(text)
        if (
            norm in _GREETINGS
            or norm in _IDENTITY_PHRASES
            or norm in _CAPABILITY_PHRASES
            or norm in _ACKNOWLEDGEMENTS
            or norm in _FAREWELLS
            or norm in _GENERIC_CONFIRMATIONS
            or norm in _EXPLICIT_CONFIRMATIONS
            or norm in _REJECTIONS
        ):
            continue
        if any(phrase in norm for phrase in _EXPLICIT_SUPPORT_PHRASES):
            continue
        msg_tokens = set(norm.split())
        if (msg_tokens & _OFF_TOPIC_TERMS) and not (msg_tokens & _DOMAIN_TERMS) and "daily brew" not in norm:
            continue
        return text

    return None


def _build_prepared_support_request(issue: str) -> dict[str, Any]:
    short_issue = issue if len(issue) <= 60 else f"{issue[:57].rstrip()}..."
    return {
        "subject": f"Daily Brew Support: {short_issue}",
        "issue": issue,
        "draft_message": (
            f"Hello Daily Brew Support Team,\n\n"
            f"I need assistance with the following question/issue:\n{issue}"
        ),
        "is_demo": True,
    }


def resolve_support_handoff(
    question: str,
    history: list[dict[str, Any]] | None = None,
) -> DeterministicTurnResult | None:
    """Handle support confirmations, rejections, and explicit support requests."""
    if is_medical_query(question):
        return None

    norm = _normalize(question)
    if not norm:
        return None

    hinglish = _is_hinglish(norm)
    pending_offer = _has_pending_support_offer(history)

    if norm in _REJECTIONS:
        if pending_offer:
            answer = (
                "Koi baat nahi! Agar aapko Daily Brew coffee ke baare mein koi aur jaankari chahiye toh poochh sakte hain."
                if hinglish
                else "No problem! Let me know if you have any other questions about Daily Brew coffee."
            )
            return DeterministicTurnResult(
                route="support_handoff",
                answer=answer,
                action_meta={
                    "pending_support_offer": False,
                    "support_accepted": False,
                    "support_rejected": True,
                    "support_request": None,
                },
            )
        return None

    is_explicit_support = _is_direct_support_request(norm)

    if norm in _GENERIC_CONFIRMATIONS:
        if not pending_offer:
            return DeterministicTurnResult(
                route="clarification",
                answer=(
                    "Could you please share what you'd like help with? "
                    "You can ask about Daily Brew products, brewing, storage, or request support."
                ),
            )
        is_explicit_support = True

    if is_explicit_support:
        issue = _find_recent_customer_issue(history)
        if issue:
            prepared = _build_prepared_support_request(issue)
            answer = (
                "Maine aapke sawaal ke aadhar par ek demo support request tayyar kar di hai. "
                "Yeh ek demo hai — yahan koi live support agent uplabdh nahi hai aur koi ticket create nahi hua hai."
                if hinglish
                else "I've prepared a demo support request based on your question below. "
                "This is a demo — no live support agent has been contacted and no ticket has been created."
            )
            return DeterministicTurnResult(
                route="support_handoff",
                answer=answer,
                action_meta={
                    "pending_support_offer": False,
                    "support_accepted": True,
                    "support_rejected": False,
                    "support_request": prepared,
                },
            )

        # No substantive issue in history: ask the customer what they need help with.
        answer = (
            "Zaroor — kripya batayein ki aapko kis cheez mein madad chahiye (jaise order number ya product sawaal), "
            "taaki main aapke liye ek demo support request tayyar kar sakoon. "
            "Dhyan dein: yeh ek demo hai, koi live agent uplabdh nahi hai."
            if hinglish
            else "I'd be happy to help prepare a support request—could you briefly share what you need help with "
            "(such as an order number or product question)? Please note this is a demo and no live support agent is available."
        )
        return DeterministicTurnResult(
            route="support_handoff",
            answer=answer,
            action_meta={
                "pending_support_offer": False,
                "support_accepted": False,
                "support_rejected": False,
                "support_request": None,
            },
        )

    return None


def compute_action_meta_for_result(result: dict[str, Any]) -> dict[str, Any] | None:
    """Derive action_meta for /api/chat responses that offer support."""
    route = result.get("route")
    answer = str(result.get("answer") or "")
    if route in ("no_context", "order_status") or _offers_support_text(answer):
        return {
            "pending_support_offer": True,
            "support_accepted": False,
            "support_rejected": False,
            "support_request": None,
        }
    return None
