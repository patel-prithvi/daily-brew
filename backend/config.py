"""Centralized configuration constants for Daily Brew API."""

from __future__ import annotations

from datetime import datetime, timedelta

# Demo reference timestamp in Indian local time (IST, UTC+05:30).
REFERENCE_TIMESTAMP_STR = "2026-12-11T08:00:00"
REFERENCE_TIMESTAMP = datetime.fromisoformat(REFERENCE_TIMESTAMP_STR)

DELAY_THRESHOLD_DAYS = 7
DELAY_CUTOFF_STR = (REFERENCE_TIMESTAMP - timedelta(days=DELAY_THRESHOLD_DAYS)).strftime(
    "%Y-%m-%dT%H:%M:%S"
)
