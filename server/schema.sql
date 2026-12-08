-- Kyiv Radar Database Schema (SQLite)
-- Database file: /opt/resell-radar-ukraine/data/rent_deals.db

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    deal_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    details TEXT,
    reporter_info TEXT,
    status TEXT DEFAULT 'pending_review',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS landlord_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    address TEXT NOT NULL,
    price TEXT NOT NULL,
    rooms INTEGER NOT NULL,
    phone TEXT NOT NULL,
    photos TEXT DEFAULT '[]',
    gpon INTEGER DEFAULT 0,
    generator INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending_review',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    moderator_notes TEXT,
    submitter_id INTEGER,
    contact_verified INTEGER DEFAULT 0,
    verified_at TEXT,
    verification_method TEXT
);

-- A self-declaration receipt, not an identity, title-deed, or copyright verification.
-- Keep private; do not expose this table or submission details through public APIs.
CREATE TABLE IF NOT EXISTS landlord_consent_receipts (
    submission_id INTEGER PRIMARY KEY,
    consent_version TEXT NOT NULL,
    statement_sha256 TEXT NOT NULL,
    accepted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_complaints_deal_id ON complaints(deal_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);
CREATE INDEX IF NOT EXISTS idx_landlords_status ON landlord_submissions(status);

-- The API creates these lazily at startup; keeping them here makes a fresh
-- restore built only from schema.sql complete. Without them the first
-- rate-limited request or media read would fail on a restored database.
CREATE TABLE IF NOT EXISTS rate_limits (
    key TEXT NOT NULL,
    timestamp REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS landlord_uploads (
    photo_id TEXT PRIMARY KEY,
    owner_telegram_id INTEGER NOT NULL,
    submission_id INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Landlord contact vault: read only by /api/send_contact, never joined into
-- the public catalog response.
CREATE TABLE IF NOT EXISTS private_deal_contacts (
    deal_id INTEGER PRIMARY KEY,
    phone TEXT NOT NULL,
    owner_name TEXT,
    phone_masked TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_landlord_uploads_submission ON landlord_uploads(submission_id);
CREATE INDEX IF NOT EXISTS idx_rate_limits_key_time ON rate_limits(key, timestamp);
