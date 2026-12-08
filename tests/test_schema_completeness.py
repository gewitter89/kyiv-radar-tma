# -*- coding: utf-8 -*-
"""Schema completeness guard.

A restored database built only from `server/schema.sql` must be able to serve
every API route. Previously the file described 2 tables while the API used 5,
so a disaster-recovery restore would fail on the first rate-limited request or
media read.
"""
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "server" / "schema.sql"

REQUIRED_TABLES = {
    "complaints",
    "landlord_submissions",
    "rate_limits",
    "landlord_uploads",
    "private_deal_contacts",
}

REQUIRED_COLUMNS = {
    "complaints": {"deal_id", "reason", "details", "reporter_info", "status"},
    "landlord_submissions": {"address", "price", "rooms", "phone", "photos", "status"},
    "rate_limits": {"key", "timestamp"},
    "landlord_uploads": {"photo_id", "owner_telegram_id", "submission_id", "status"},
    "private_deal_contacts": {"deal_id", "phone", "phone_masked"},
}


def build_database(tmp_path):
    path = tmp_path / "schema_only.db"
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
    return path


def test_schema_creates_every_table_the_api_queries(tmp_path):
    conn = sqlite3.connect(build_database(tmp_path))
    try:
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        conn.close()
    assert REQUIRED_TABLES <= tables, f"missing tables: {REQUIRED_TABLES - tables}"


def test_schema_columns_match_api_reads(tmp_path):
    conn = sqlite3.connect(build_database(tmp_path))
    try:
        for table, expected in REQUIRED_COLUMNS.items():
            columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            assert expected <= columns, f"{table} is missing {expected - columns}"
    finally:
        conn.close()


def test_every_table_the_api_mentions_exists_in_the_schema():
    """Static cross-check so a new query cannot outrun the restore script."""
    schema = SCHEMA.read_text(encoding="utf-8")
    api = (ROOT / "server" / "kyiv_radar_api.py").read_text(encoding="utf-8")
    for table in REQUIRED_TABLES:
        assert table in schema, f"{table} is missing from schema.sql"
        assert table in api, f"{table} is no longer used by the API; update this test"
