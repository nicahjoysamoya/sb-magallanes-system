"""Sign-in protection: sessions, CSRF tokens, role checks, lockout, security headers."""
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urlparse

from flask import abort, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .config import (LOGIN_LOCK_MINUTES, LOGIN_MAX_FAILS, MIN_PASSWORD_LENGTH,
                     ROLE_ADMIN, ROLE_ENCODER)
from .database import execute, query
from .utils import now_iso


# ---------- passwords ----------
def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    return check_password_hash(stored_hash, password)


def validate_password(password: str, username: str = ""):
    """Return an error message, or None when the password is acceptable."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if len(password) > 128:
        return "Password is too long (maximum 128 characters)."
    if password.isdigit() or password.isalpha():
        return "Use a mix of letters and numbers."
    if username and password.lower() == username.lower():
        return "Password must not be the same as the username."
    return None


# ---------- sessions ----------
def load_user():
    g.user = None
    uid = session.get("uid")
    if uid:
        row = query("SELECT * FROM users WHERE id = ? AND active = 1", (uid,), one=True)
        if row:
            g.user = row
        else:
            session.pop("uid", None)


def login_user(user):
    session.clear()
    session["uid"] = user["id"]
    session["csrf"] = secrets.token_urlsafe(32)
    session.permanent = True


def logout_user():
    session.clear()


def landing_for(user) -> str:
    if user["role"] == ROLE_ADMIN:
        return url_for("admin_overview.index")
    if user["role"] == ROLE_ENCODER:
        return url_for("staff_violations.listing")
    return url_for("staff_dashboard.index")


def safe_next(target):
    """Only allow redirects to paths on this site."""
    if not target:
        return None
    parts = urlparse(target)
    if parts.scheme or parts.netloc or not target.startswith("/") or target.startswith("//"):
        return None
    return target


# ---------- CSRF ----------
def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(str(sent), str(session.get("csrf", ""))):
            abort(400, "Your session expired or the form was invalid. Please go back, refresh the page and try again.")


# ---------- role checks ----------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login", next=request.path))
            if g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def enforce_password_change():
    """Users flagged with must_change can only open the change-password page."""
    if g.user and g.user["must_change"]:
        if request.endpoint not in ("auth.change_password", "auth.logout", "static"):
            return redirect(url_for("auth.change_password"))
    return None


# ---------- sign-in lockout ----------
def is_locked(username: str) -> bool:
    since = datetime.now(timezone.utc) - timedelta(minutes=LOGIN_LOCK_MINUTES)
    threshold = since.isoformat(timespec="seconds")
    last_ok = query("SELECT MAX(ts) t FROM login_attempts WHERE username = ? COLLATE NOCASE AND success = 1",
                    (username,), one=True)
    if last_ok and last_ok["t"] and last_ok["t"] > threshold:
        threshold = last_ok["t"]
    row = query("SELECT COUNT(*) c FROM login_attempts WHERE username = ? COLLATE NOCASE AND success = 0 AND ts > ?",
                (username, threshold), one=True)
    return row["c"] >= LOGIN_MAX_FAILS


def record_attempt(username: str, success: bool):
    execute("INSERT INTO login_attempts(username, ts, success) VALUES (?,?,?)",
            (username[:80], now_iso(), 1 if success else 0))
    old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(timespec="seconds")
    execute("DELETE FROM login_attempts WHERE ts < ?", (old,))


# ---------- response headers ----------
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if resp.mimetype == "text/html":
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'")
        if getattr(g, "user", None):
            resp.headers["Cache-Control"] = "no-store"
    return resp
