"""SQLite connection helpers (one connection per request)."""
import sqlite3

from flask import current_app, g

from .schema import SCHEMA


def connect(path=None):
    conn = sqlite3.connect(path or current_app.config["DB_PATH"], timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    """Run one write statement and commit. Returns the new row id."""
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def init_db(path=None):
    """Create missing tables, then upgrade older databases (safe to run many times)."""
    from .migrations import migrate
    conn = connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    migrate(conn)
    conn.close()
