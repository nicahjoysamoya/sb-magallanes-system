"""Application factory: wires settings, security, pages and background jobs together."""
import os
import secrets
from datetime import timedelta

from flask import Flask, g, render_template, request

from . import config
from .database import close_db, init_db
from .security import (add_security_headers, check_csrf, csrf_token, enforce_password_change,
                       load_user)
from .services import accounts, backup, feedback, site
from .services.ordinances import status_of
from .utils import ago, fmt_date, fmt_dt, fmt_short


def _secret_key():
    env = os.environ.get("SBM_SECRET_KEY")
    if env:
        return env
    config.INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    path = config.SECRET_KEY_FILE
    if path.exists():
        return path.read_text().strip()
    key = secrets.token_hex(32)
    path.write_text(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


def _ensure_first_admin():
    """If there is no active System Admin yet, create one with a random password."""
    if accounts.active_admin_count() > 0:
        return
    username = "admin"
    if accounts.by_username(username):
        username = "admin" + secrets.token_hex(2)
    password = accounts.random_password()
    accounts.create(username, "System Administrator", config.ROLE_ADMIN, password, must_change=True)
    line = "=" * 64
    print(f"\n{line}\n FIRST RUN: administrator account created\n"
          f"   username: {username}\n   password: {password}\n"
          f" You will be asked to change this password when you sign in.\n{line}\n")


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=None,
        DB_PATH=config.DB_PATH,
        UPLOAD_DIR=config.UPLOAD_DIR,
        BACKUP_DIR=config.BACKUP_DIR,
        MAX_CONTENT_LENGTH=config.MAX_UPLOAD_MB * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SBM_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        FIRST_ADMIN=True,
        START_SCHEDULER=True,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"]:
        app.config["SECRET_KEY"] = _secret_key()

    for folder in (app.config["UPLOAD_DIR"], app.config["BACKUP_DIR"]):
        os.makedirs(folder, exist_ok=True)

    # --- request lifecycle ---
    @app.before_request
    def _before():
        if request.endpoint == "static":
            g.user = None
            return None
        load_user()
        check_csrf()
        return enforce_password_change()

    app.after_request(add_security_headers)
    app.teardown_appcontext(close_db)

    # --- template helpers ---
    app.add_template_filter(fmt_dt, "dt")
    app.add_template_filter(fmt_date, "d")
    app.add_template_filter(fmt_short, "short")
    app.add_template_filter(ago, "ago")
    app.add_template_filter(lambda role: config.ROLE_LABELS.get(role, role), "role_label")

    @app.context_processor
    def _inject():
        return dict(site_name=config.SITE_NAME, site_short=config.SITE_SHORT, stages=config.STAGES,
                    csrf_token=csrf_token, site_info=site.site_info, status_of=status_of,
                    ROLE_ADMIN=config.ROLE_ADMIN, ROLE_STAFF=config.ROLE_STAFF,
                    ROLE_ENCODER=config.ROLE_ENCODER, fb_counts=feedback.counts,
                    fb_status_labels=feedback.STATUSES)

    # --- pages ---
    from .routes import (admin_audit, admin_overview, admin_site, admin_users, assistant_api, auth,
                         public, staff_dashboard, staff_feedback, staff_maintenance,
                         staff_ordinances, staff_violations)
    for module in (public, auth, assistant_api, staff_dashboard, staff_ordinances, staff_violations,
                   staff_maintenance, staff_feedback, admin_overview, admin_users, admin_audit, admin_site):
        app.register_blueprint(module.bp)

    # --- friendly error pages ---
    messages = {
        400: ("Request not accepted", None),
        403: ("Access denied", "Your account does not have permission to open this page."),
        404: ("Page not found", "The page you are looking for does not exist."),
        413: ("File too large", f"Uploads can be at most {config.MAX_UPLOAD_MB} MB."),
        500: ("Something went wrong", "An unexpected error happened. Please try again."),
    }

    def _error(err):
        code = getattr(err, "code", 500)
        title, default = messages.get(code, messages[500])
        text = getattr(err, "description", None) if code == 400 else default
        return render_template("error.html", code=code, title=title, message=text or default or title), code

    for code in messages:
        app.register_error_handler(code, _error)

    with app.app_context():
        init_db()
        if app.config["FIRST_ADMIN"]:
            _ensure_first_admin()

    if not app.testing and app.config["START_SCHEDULER"]:
        backup.start_scheduler(app.config["DB_PATH"], app.config["BACKUP_DIR"])
    return app
