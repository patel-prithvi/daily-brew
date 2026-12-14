"""SQLite database connection and schema initialization for Daily Brew Part C.

All dataset timestamps are stored as ISO 8601 strings (``YYYY-MM-DDTHH:MM:SS``)
representing Indian local time (IST, UTC+05:30).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "daily_brew.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the SQLite database path, defaulting to ``data/daily_brew.db``."""
    return DEFAULT_DB_PATH if db_path is None else Path(db_path)


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with ``sqlite3.Row`` and foreign keys enabled.

    ``check_same_thread=False`` is required because FastAPI may enter/exit the
    per-request ``get_db`` generator dependency on one anyio worker thread while
    executing the synchronous route handler on another. Each request still gets
    its own dedicated connection.
    """
    target_path = resolve_db_path(db_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target_path, check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection with safe commit/rollback/close."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> Path:
    """Idempotently initialize the SQLite schema without modifying existing data."""
    target_path = resolve_db_path(db_path)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_connection(target_path) as conn:
        conn.executescript(schema_sql)
    return target_path
