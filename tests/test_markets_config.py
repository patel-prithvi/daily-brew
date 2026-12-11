"""Lightweight validation tests for config/markets.json."""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "markets.json"
REQUIRED_MARKET_KEYS = {
    "market_name",
    "currency_code",
    "currency_symbol",
    "supported_languages",
    "time_zone",
    "delivery_address_terminology",
    "kb_location",
}


def _load_markets_config() -> dict:
    assert CONFIG_PATH.exists(), "config/markets.json must exist"
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def test_markets_config_has_india_as_default() -> None:
    config = _load_markets_config()
    assert config.get("default_market") == "IN"
    assert "IN" in config.get("markets", {})
    assert "AE" in config.get("markets", {})


def test_all_markets_have_required_fields() -> None:
    config = _load_markets_config()
    for code, market in config["markets"].items():
        missing = REQUIRED_MARKET_KEYS - set(market.keys())
        assert not missing, f"Market {code} missing keys: {missing}"
        assert isinstance(market["supported_languages"], list)
        assert len(market["supported_languages"]) >= 1
        addr = market["delivery_address_terminology"]
        assert isinstance(addr, dict)
        assert "region_label" in addr
        assert "postal_code_label" in addr
        assert isinstance(addr.get("required_fields"), list) and addr["required_fields"]


def test_india_market_matches_existing_kb_and_currency() -> None:
    config = _load_markets_config()
    india = config["markets"]["IN"]
    assert india["currency_code"] == "INR"
    assert india["currency_symbol"] == "₹"
    assert india["time_zone"] == "Asia/Kolkata"
    assert "en" in india["supported_languages"]
    kb_dir = Path(__file__).resolve().parent.parent / india["kb_location"]
    assert kb_dir.is_dir()
    assert len(list(kb_dir.glob("*.txt"))) == 20


def test_uae_market_configuration_and_pending_business_approvals() -> None:
    config = _load_markets_config()
    uae = config["markets"]["AE"]
    assert uae["currency_code"] == "AED"
    assert uae["currency_symbol"] == "AED"
    assert uae["time_zone"] == "Asia/Dubai"
    assert "en" in uae["supported_languages"]
    assert "ar" in uae["supported_languages"]
    assert uae["delivery_address_terminology"]["region_label"] == "Emirate"
    assert "pending_business_approval" in uae
    assert len(uae["pending_business_approval"]) >= 1
