"""The UnderCover database: SQLite, seeded from the records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parent.parent / "data"
DEFAULT_DB = Path(__file__).resolve().parent / "undercover.db"

SCHEMA = """
DROP TABLE IF EXISTS steps;
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS policies;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS plans;
CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    position INTEGER NOT NULL,
    customer_id TEXT NOT NULL,
    record TEXT NOT NULL,
    status TEXT NOT NULL,
    decision TEXT,
    payout REAL,
    reasons TEXT,
    policy_section TEXT,
    decided_at TEXT,
    paid_amount REAL,
    paid_at TEXT
);
CREATE TABLE policies (policy_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE customers (customer_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE plans (plan TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE steps (
    step_id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims (claim_id),
    thread_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def db_path() -> Path:
    """Return the database file: UNDERCOVER_DB if set, or backend/undercover.db."""
    return Path(os.environ.get("UNDERCOVER_DB", DEFAULT_DB))


def connect() -> sqlite3.Connection:
    """Open the database, with rows readable by column name."""
    conn = sqlite3.connect(db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """Give a request its own connection, committed when the request succeeds."""
    with closing(connect()) as conn, conn:
        yield conn


def read_json(name: str) -> Any:
    """Read one of the JSON records in data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def seed() -> None:
    """Rebuild the database from the records in data/."""
    claims = read_json("claims.json")
    for claim in claims:
        del claim["status"]
    with closing(connect()) as conn, conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO claims (claim_id, position, customer_id, record, status)"
            " VALUES (?, ?, ?, ?, 'waiting')",
            [
                (c["claim_id"], i, c["customer_id"], json.dumps(c))
                for i, c in enumerate(claims, start=1)
            ],
        )
        conn.executemany(
            "INSERT INTO policies VALUES (?, ?)",
            [(p["policy_id"], json.dumps(p)) for p in read_json("policies.json")],
        )
        conn.executemany(
            "INSERT INTO customers VALUES (?, ?)",
            [(c["customer_id"], json.dumps(c)) for c in read_json("customers.json")],
        )
        conn.executemany(
            "INSERT INTO plans VALUES (?, ?)",
            [(p["plan"], json.dumps(p)) for p in read_json("plans.json")["plans"]],
        )
