"""Tests for the Daily Brew knowledge base files in kb/."""

from pathlib import Path

KB_DIR = Path(__file__).resolve().parent.parent / "kb"

EXPECTED_TOPICS = {
    "storage",
    "brewing",
    "health-safety",
    "orders",
    "caffeine",
    "products",
    "offers",
}

ORIGINAL_ENTRIES = {
    "kb-001": {
        "topic": "storage",
        "text": (
            "Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish "
            "within 7 days. Store coffee beans in an airtight container away from "
            "sunlight; use within 4 weeks of opening."
        ),
    },
    "kb-002": {
        "topic": "brewing",
        "text": (
            "For cold brew at home, mix 1 part coarse-ground coffee with 8 parts "
            "cold water, steep in the fridge for 12–16 hours, then strain."
        ),
    },
    "kb-003": {
        "topic": "health-safety",
        "text": (
            "Daily Brew products are food, not medicine. For pregnancy, heart "
            "conditions, or medication questions, advise the customer to consult "
            "their doctor. Never give medical advice."
        ),
    },
    "kb-004": {
        "topic": "orders",
        "text": (
            "Orders ship in 1–2 business days. Delivery takes 3–7 business days "
            "depending on pin code. For order status, ask for the order number "
            "and hand over to the support team."
        ),
    },
    "kb-005": {
        "topic": "caffeine",
        "text": (
            "One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. "
            "One cup of our instant coffee has about 60 mg."
        ),
    },
}


def _parse_kb_file(path: Path) -> dict[str, str]:
    """Parse a knowledge base text file into id, topic, and text fields."""
    content = path.read_text(encoding="utf-8")
    parsed: dict[str, str] = {}

    for line in content.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        parsed[key.strip()] = value.strip()

    return parsed


def test_knowledge_base_has_exactly_20_files() -> None:
    """Verify kb/ contains exactly 20 .txt knowledge base files."""
    files = sorted(KB_DIR.glob("*.txt"))
    assert len(files) == 20
    assert len(list(KB_DIR.iterdir())) == 20


def test_knowledge_base_files_valid_utf8_and_fields() -> None:
    """Verify all KB files are valid UTF-8 with non-empty id, topic, and text."""
    files = sorted(KB_DIR.glob("*.txt"))
    seen_ids: set[str] = set()
    seen_topics: set[str] = set()

    for path in files:
        entry = _parse_kb_file(path)
        assert set(entry.keys()) == {"id", "topic", "text"}, (
            f"{path.name} has unexpected fields: {set(entry.keys())}"
        )

        entry_id = entry["id"]
        topic = entry["topic"]
        text = entry["text"]

        assert entry_id, f"{path.name} has an empty id"
        assert topic, f"{path.name} has an empty topic"
        assert text, f"{path.name} has an empty text"

        assert entry_id == path.stem, (
            f"{path.name} id '{entry_id}' does not match filename stem '{path.stem}'"
        )
        assert entry_id not in seen_ids, f"Duplicate id found: {entry_id}"

        seen_ids.add(entry_id)
        seen_topics.add(topic)

    assert seen_topics == EXPECTED_TOPICS


def test_original_assignment_entries_unchanged() -> None:
    """Verify the five original assignment entries remain unchanged."""
    for entry_id, expected in ORIGINAL_ENTRIES.items():
        path = KB_DIR / f"{entry_id}.txt"
        assert path.exists(), f"Missing original entry {path.name}"

        entry = _parse_kb_file(path)
        assert entry["id"] == entry_id
        assert entry["topic"] == expected["topic"]
        assert entry["text"] == expected["text"]
