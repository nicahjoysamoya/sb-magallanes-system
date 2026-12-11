"""Small helpers shared by many modules."""
from datetime import date, datetime, timezone

from .config import PH_TZ


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today_ph() -> date:
    return datetime.now(PH_TZ).date()


def clean_text(value, max_len=500) -> str:
    """Trim whitespace and cap the length of user input."""
    return (value or "").strip()[:max_len]


def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_date(value):
    """Return a date from 'YYYY-MM-DD' or None."""
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def like_pattern(term: str) -> str:
    """Escape LIKE wildcards so user text is matched literally."""
    term = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{term}%"


def fmt_dt(iso_value) -> str:
    if not iso_value:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_value)
    except ValueError:
        return str(iso_value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(PH_TZ).strftime("%b %d, %Y %I:%M %p")


def fmt_date(value) -> str:
    if not value:
        return "—"
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%b %d, %Y")
    except ValueError:
        return str(value)


def fmt_short(value) -> str:
    """'Jan 12' (portable: no %-d)."""
    if not value:
        return ""
    try:
        d = datetime.strptime(value[:10], "%Y-%m-%d")
    except ValueError:
        return str(value)
    return f"{d:%b} {d.day}"


def ago(iso_value) -> str:
    """'today', '1 day ago', '3 weeks ago'."""
    try:
        dt = datetime.fromisoformat(iso_value)
    except (TypeError, ValueError):
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    days = (datetime.now(timezone.utc) - dt).days
    if days <= 0:
        return "today"
    if days == 1:
        return "1 day ago"
    if days < 14:
        return f"{days} days ago"
    if days < 60:
        return f"{days // 7} weeks ago"
    return fmt_dt(iso_value)[:12]
