# SB Magallanes Ordinance Tracking System

A web system for the Sangguniang Bayan of Magallanes, Cavite, built with Python (Flask) and SQLite.
It has three parts: a **public website** (no sign-in), a **staff area**, and a **system admin area**.
The look follows the green design: olive header, menu and footer (#2e3a14) with green accents (#96cf91, #72b36c),
the municipal hall photo in the header, the SB seal on the left, serif headings (Bitter) and Public Sans text.
The fonts are bundled in app/static/fonts, so the site looks the same with no internet.

## Quick start

1. Install Python 3.9 or newer.
2. Open a terminal in this folder and run:

   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)   or   source .venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   python run.py
   ```
3. On the **first run** the terminal prints the administrator username and a random password. Copy it.
4. Open http://127.0.0.1:5000. The public website opens right away. Click **Sign In** (top right) to use the staff or admin areas. You will be asked to change the first password.
5. Optional, for a demonstration: `python manage.py seed-demo` adds sample ordinances, committees and two demo accounts (`staff` and `pnp`, passwords are printed). Delete `instance/sb_magallanes.db` before real use to remove the sample data.

**Updating from the earlier (maroon) version:** copy your old `instance/` folder into this folder and run
`python run.py`. The database is upgraded automatically on start-up (and again after restoring an older backup):
existing user names are split into First name / Middle name / Surname / Suffix, and older feedback messages get a
reference code (unreviewed ones become New, reviewed ones become Closed). Check the split names once on
Users & Roles and correct any that look wrong (for example two-word first names). Nothing is deleted.

Other commands: `python manage.py create-user USERNAME "Full Name" ROLE`, `python manage.py reset-password USERNAME`.
Roles: `system_admin`, `sb_staff`, `pnp_encoder`. Run the checks with `python -m unittest discover -s tests -v`.

## What each part does

| Part | Who | Features |
|---|---|---|
| **Public website** (`/`) | Anyone, no sign-in | Menu: Home, Search Ordinances, Dashboard, Ask the Assistant, Sign In. Home asks "What would you like to do?" with four choices. Search has one box with the rest under More filters. Ordinance page with stage tracker and dates, sanctions, total violation count, view/download of **published** documents. Feedback form (anonymous option) that gives a **reference code** (e.g. FB-2026-7KQ3MX); **Check for a reply** page where the sender reads the SB Office's answer and can send a follow-up. Small draggable **?** circle that opens Ask the Assistant. Assistant (English, Filipino, Taglish) |
| **Staff area** (`/staff`) | SB Staff, PNP Violation Encoder | Executive dashboard, ordinance repository with upload, stage tracker with history log (Filing to Publication), committee assignment and actions, sanction setup, PNP violation reports (encoded by PNP encoder accounts only; SB staff can view and search them), **Feedback inbox** (statuses New, In progress, Answered, Closed; reply as the SB Office; saved replies; drafts; link a related ordinance; internal notes; activity log), maintenance of committees and categories, assistant on internal records. Monitoring and Report tabs are empty for now. PNP encoders see only their own violation reports. |
| **System admin** (`/admin`) | System Admin | Users and roles (the admin types a temporary password and gives it to the new user in person; separate First name, Middle name, Surname, Suffix and Email; lists show "Surname, First M."), permission matrix, audit trail, backup (manual and automatic) and restore, privacy status, public site information (footer) |

The admin cannot file ordinances or encode violations, and SB staff cannot encode violations (separation of duties: only PNP encoder accounts encode violation reports).

## Project layout (one job per file)

```
run.py                     starts the server
manage.py                  command-line tools (create users, demo data)
app/
  __init__.py              builds the app and connects everything
  config.py                settings: stages, roles, limits
  database.py, schema.py   SQLite connection and table definitions
  security.py              sign-in protection, CSRF, role checks, lockout, headers
  utils.py                 small helpers (dates, text cleaning)
  services/                business logic
    ordinances.py          queries, stage changes, dashboard numbers
    violations.py          PNP violation reports
    assistant.py           record-grounded assistant
    backup.py              backup, restore, automatic schedule
    accounts.py            user accounts
    audit.py               audit trail
    uploads.py             safe document uploads
    site.py                footer info and backup settings
    feedback.py            reference codes, replies, statuses, follow-ups
    names.py               first / middle / surname / suffix helpers
  migrations.py            upgrades older databases automatically
  routes/                  one file per page group
    public.py  auth.py  assistant_api.py
    staff_dashboard.py  staff_ordinances.py  staff_violations.py  staff_maintenance.py  staff_feedback.py
    admin_overview.py  admin_users.py  admin_audit.py  admin_site.py
  templates/               HTML pages (layouts/, partials/, public/, staff/, admin/, auth/)
  static/                  css/style.css, fonts/, js/ (help circle, assistant chat, forms, feedback code), img/
tests/test_system.py       automated checks
instance/                  created at run time: database, uploads, backups, secret key (keep private)
```

## Feedback reference codes

Codes look like `FB-2026-7KQ3MX`: the year plus six random letters and numbers. They are random (not 0001, 0002...)
so nobody can read other people's messages by guessing the next number. The check page also blocks a device after
15 wrong codes in an hour, and the code is never put in the page address. The public sees only their own messages
and the SB Office's replies, never staff names or internal notes. Edit the saved replies in `app/config.py`
(`FEEDBACK_TEMPLATES`).

## The assistant

It answers only from records in the database, always shows the ordinance it used as a source, and says
"I couldn't find a matching record" instead of guessing. It never reveals violator names; it only gives totals.
Public visitors get public data. SB Staff also get internal details (such as where a physical copy is kept).
It uses rule-based matching, so it works offline with no API key. It is **not** a large language model.
To connect one later, change `ask()` in `app/services/assistant.py` and keep the same rules: retrieve records first, answer only from them, return the sources.

## Security built in

Passwords are hashed; sign-in locks for 15 minutes after 5 failed tries; every form has a CSRF token; all
database queries are parameterized; pages escape user text; uploads accept only real PDF/DOC/DOCX files up to 15 MB
and are stored under random names; unpublished documents are never public; private pages need the right role;
security headers and a strict content policy are on; first and reset passwords must be changed at next sign-in;
important actions are recorded in the audit trail.

## Before real use

- Fill in the footer (Admin, then Site Info). Add the committees and categories (Staff, then Maintenance).
- Run behind HTTPS and set `SBM_HTTPS=1` so cookies are marked secure. `pip install waitress` is used automatically by `run.py`.
- Keep the `instance/` folder private and back it up off the computer too (it holds the database, uploads and secret key).
- Backups run on the schedule set in Admin (daily by default) while the server is running, and the 30 newest are kept.
- Data privacy: have the SB's data protection officer review how violator details are collected and kept (RA 10173).
