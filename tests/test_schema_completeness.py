# -*- coding: utf-8 -*-
"""Schema completeness guard.

A database restored only from `server/schema.sql` must be able to serve every
API route. The file used to describe 2 of the 5 tables the API queries, so a
disaster-recovery restore failed on the first rate-limited request or media read.
"""
import sqlite3

ROOT = __file__
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "server" / "schema.sql"

REQUIRED_TABLES = {
    "complaints",
    "landlord_submissions",
    "landlord_uploads",
    "private_deal_contacts",
    "rate_limits",
    "landlord_consent_receipts",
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


def test_every_required_table_is_named_in_the_api_module():
    api = (ROOT / "server" / "kyiv_radar_api.py").read_text(encoding="utf-8")
    for table in REQUIRED_TABLES:
        assert table in api, f"{table} is declared in schema.sql but unused; update this test"
