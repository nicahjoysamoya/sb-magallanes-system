"""Upgrades older databases in place, so existing records keep working after an update.

Runs on every start-up and after a backup is restored. Each step only acts when needed.
"""
import secrets

from .schema import ADDED_COLUMNS, LATE_INDEXES
from .services.names import full_name, split_full_name

CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # no 0/O or 1/I, so codes are easy to read aloud


def new_ref_code(conn, year: int) -> str:
    """A reference code like FB-2026-7KQ3MX. Random, so codes cannot be guessed one after another."""
    while True:
        code = f"FB-{year}-" + "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if not conn.execute("SELECT 1 FROM feedback WHERE ref_code = ?", (code,)).fetchone():
            return code


def _columns(conn, table):
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def migrate(conn):
    # 1. add columns that older versions did not have
    for table, cols in ADDED_COLUMNS.items():
        have = _columns(conn, table)
        for name, ddl in cols:
            if name not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
    conn.executescript(LATE_INDEXES)

    # 1b. account emails were removed: forget any mail server login a test version saved
    conn.execute("DELETE FROM settings WHERE key = 'mail_mode' OR key LIKE 'smtp\\_%' ESCAPE '\\'")
    conn.execute("DROP TABLE IF EXISTS outbox")

    # 2. users: split the old single full name into first / middle / surname / suffix
    rows = conn.execute("SELECT id, full_name FROM users WHERE first_name = '' AND surname = ''").fetchall()
    for uid, old in rows:
        n = split_full_name(old)
        conn.execute("UPDATE users SET first_name = ?, middle_name = ?, surname = ?, suffix = ?, full_name = ? WHERE id = ?",
                     (n["first_name"], n["middle_name"], n["surname"], n["suffix"],
                      full_name(n["first_name"], n["middle_name"], n["surname"], n["suffix"]) or old, uid))

    # 3. feedback: give older messages a reference code and a status
    rows = conn.execute("SELECT id, created_at, reviewed, reviewed_at FROM feedback WHERE ref_code IS NULL").fetchall()
    for fid, created, reviewed, reviewed_at in rows:
        year = int((created or "2026")[:4])
        status = "closed" if reviewed else "new"
        conn.execute("UPDATE feedback SET ref_code = ?, status = ?, opened_at = ?, updated_at = ? WHERE id = ?",
                     (new_ref_code(conn, year), status, reviewed_at if reviewed else None, reviewed_at or created, fid))
        conn.execute("INSERT INTO feedback_entries(feedback_id, kind, body, created_at) VALUES (?,?,?,?)",
                     (fid, "activity", "Received from the public site", created))
        if reviewed:
            conn.execute("INSERT INTO feedback_entries(feedback_id, kind, body, created_at) VALUES (?,?,?,?)",
                         (fid, "activity", "Marked as reviewed (before replies were added), status set to Closed",
                          reviewed_at or created))
    conn.commit()
