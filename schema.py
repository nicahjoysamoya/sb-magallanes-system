"""Database tables. Created automatically on first run."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL,
    first_name TEXT NOT NULL DEFAULT '',
    middle_name TEXT NOT NULL DEFAULT '',
    surname TEXT NOT NULL DEFAULT '',
    suffix TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('system_admin','sb_staff','pnp_encoder')),
    active INTEGER NOT NULL DEFAULT 1,
    must_change INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_login TEXT
);
CREATE TABLE IF NOT EXISTS committees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS ordinances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL,
    year INTEGER NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    category_id INTEGER REFERENCES categories(id),
    committee_id INTEGER REFERENCES committees(id),
    stage TEXT NOT NULL DEFAULT 'Filing',
    sanction TEXT NOT NULL DEFAULT '',
    storage_location TEXT NOT NULL DEFAULT '',
    file_name TEXT,
    file_original TEXT,
    created_by INTEGER REFERENCES users(id),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (number, year)
);
CREATE TABLE IF NOT EXISTS stage_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordinance_id INTEGER NOT NULL REFERENCES ordinances(id) ON DELETE CASCADE,
    stage TEXT NOT NULL,
    action_date TEXT,
    notes TEXT NOT NULL DEFAULT '',
    changed_by INTEGER REFERENCES users(id),
    changed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS committee_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordinance_id INTEGER NOT NULL REFERENCES ordinances(id) ON DELETE CASCADE,
    committee_id INTEGER REFERENCES committees(id),
    action TEXT NOT NULL,
    scheduled_date TEXT,
    notes TEXT NOT NULL DEFAULT '',
    created_by INTEGER REFERENCES users(id),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordinance_id INTEGER NOT NULL REFERENCES ordinances(id),
    report_no TEXT NOT NULL UNIQUE,
    violator_name TEXT NOT NULL,
    offense_date TEXT NOT NULL,
    location TEXT NOT NULL,
    offense TEXT NOT NULL,
    encoded_by INTEGER REFERENCES users(id),
    encoded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT '',
    message TEXT NOT NULL,
    anonymous INTEGER NOT NULL DEFAULT 0,
    ip_hash TEXT,
    created_at TEXT NOT NULL,
    reviewed INTEGER NOT NULL DEFAULT 0,
    reviewed_by INTEGER REFERENCES users(id),
    reviewed_at TEXT,
    ref_code TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    committee_id INTEGER REFERENCES committees(id),
    ordinance_id INTEGER REFERENCES ordinances(id),
    reply_draft TEXT NOT NULL DEFAULT '',
    opened_at TEXT,
    answered_at TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS feedback_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    feedback_id INTEGER NOT NULL REFERENCES feedback(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('reply','followup','note','activity')),
    body TEXT NOT NULL,
    user_id INTEGER REFERENCES users(id),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS code_lookups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_hash TEXT NOT NULL,
    ts TEXT NOT NULL,
    success INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    user_id INTEGER,
    username TEXT,
    action TEXT NOT NULL,
    record TEXT NOT NULL DEFAULT '',
    ip TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    ts TEXT NOT NULL,
    success INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ord_stage ON ordinances(stage);
CREATE INDEX IF NOT EXISTS idx_viol_ord ON violations(ordinance_id);
CREATE INDEX IF NOT EXISTS idx_hist_ord ON stage_history(ordinance_id);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts);
CREATE INDEX IF NOT EXISTS idx_attempts ON login_attempts(username, ts);
CREATE INDEX IF NOT EXISTS idx_fbe_fb ON feedback_entries(feedback_id);
CREATE INDEX IF NOT EXISTS idx_lookups ON code_lookups(ip_hash, ts);
"""

# Columns added after the first release. Older databases get them on start-up (see migrations.py).
ADDED_COLUMNS = {
    "users": [
        ("first_name", "TEXT NOT NULL DEFAULT ''"),
        ("middle_name", "TEXT NOT NULL DEFAULT ''"),
        ("surname", "TEXT NOT NULL DEFAULT ''"),
        ("suffix", "TEXT NOT NULL DEFAULT ''"),
        ("email", "TEXT NOT NULL DEFAULT ''"),
    ],
    "feedback": [
        ("ref_code", "TEXT"),
        ("status", "TEXT NOT NULL DEFAULT 'new'"),
        ("committee_id", "INTEGER REFERENCES committees(id)"),
        ("ordinance_id", "INTEGER REFERENCES ordinances(id)"),
        ("reply_draft", "TEXT NOT NULL DEFAULT ''"),
        ("opened_at", "TEXT"),
        ("answered_at", "TEXT"),
        ("updated_at", "TEXT"),
    ],
}

# Indexes on added columns: created after the columns exist.
LATE_INDEXES = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_fb_code ON feedback(ref_code);
CREATE INDEX IF NOT EXISTS idx_fb_status ON feedback(status);
"""
