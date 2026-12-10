"""Command-line tools.

  python manage.py create-user USERNAME "Full Name" ROLE     (ROLE: system_admin, sb_staff, pnp_encoder)
                                                              the name is split into first / middle / surname;
                                                              fix it later on the admin Edit user page if needed
  python manage.py reset-password USERNAME
  python manage.py seed-demo                                  (sample records for demonstration only)
"""
import getpass
import sys

from app import create_app
from app.config import ROLE_ADMIN, ROLE_ENCODER, ROLE_LABELS, ROLE_STAFF
from app.database import execute, query
from app.security import hash_password, validate_password
from datetime import timedelta

from app.services import accounts, feedback, ordinances, violations
from app.utils import today_ph

app = create_app({"FIRST_ADMIN": False, "START_SCHEDULER": False})


def ask_password(username):
    while True:
        pw = getpass.getpass("New password: ")
        error = validate_password(pw, username)
        if error:
            print(error)
            continue
        if pw != getpass.getpass("Repeat password: "):
            print("Passwords do not match.")
            continue
        return pw


def create_user(username, full_name, role):
    if role not in ROLE_LABELS:
        sys.exit(f"Unknown role. Use one of: {', '.join(ROLE_LABELS)}")
    if accounts.by_username(username):
        sys.exit("That username already exists.")
    accounts.create(username, full_name, role, ask_password(username))
    print(f"Created {username} ({ROLE_LABELS[role]}).")


def reset_password(username):
    user = accounts.by_username(username)
    if not user:
        sys.exit("No such user.")
    execute("UPDATE users SET password_hash = ?, must_change = 1 WHERE id = ?",
            (hash_password(ask_password(username)), user["id"]))
    print("Password reset. The user must change it at next sign-in.")


def seed_demo():
    if query("SELECT 1 FROM ordinances LIMIT 1", one=True):
        sys.exit("The database already has ordinances. Demo data was not added.")
    for name in ("Traffic and Transportation", "Environment and Sanitation", "Peace and Order", "Health and Social Welfare"):
        execute("INSERT OR IGNORE INTO categories(name) VALUES (?)", (name,))
    for name in ("Committee on Transportation", "Committee on Environmental Protection", "Committee on Peace and Order", "Committee on Health"):
        execute("INSERT OR IGNORE INTO committees(name) VALUES (?)", (name,))
    cat = {r["name"]: r["id"] for r in query("SELECT * FROM categories")}
    com = {r["name"]: r["id"] for r in query("SELECT * FROM committees")}
    created = []
    demo_people = (
        ("staff", {"first_name": "Demo", "middle_name": "", "surname": "Staff", "suffix": ""}, ROLE_STAFF),
        ("pnp", {"first_name": "Demo", "middle_name": "", "surname": "Encoder", "suffix": ""}, ROLE_ENCODER),
    )
    for username, names, role in demo_people:
        if not accounts.by_username(username):
            pw = accounts.random_password()
            accounts.create(username, "", role, pw, must_change=True, names=names, email=f"{username}@example.com")
            created.append((username, pw))
    staff_id = accounts.by_username("staff")["id"]
    pnp_id = accounts.by_username("pnp")["id"]  # only PNP encoders encode violation reports
    samples = [
        ("12", 2025, "Tricycle Regulation", "Traffic and Transportation", "Committee on Transportation", "Publication", "Sample fine (demo data)"),
        ("15", 2025, "Solid Waste Segregation", "Environment and Sanitation", "Committee on Environmental Protection", "Publication", "Sample penalty (demo data)"),
        ("18", 2026, "Curfew for Minors", "Peace and Order", "Committee on Peace and Order", "Second Reading", ""),
        ("19", 2026, "Anti-Dengue Cleanup Drive", "Health and Social Welfare", "Committee on Health", "Committee Review", ""),
    ]
    ids = {}
    for number, year, title, c, m, stage, sanction in samples:
        oid = ordinances.create(number, year, title, "Sample record for demonstration only.", cat[c], com[m],
                                sanction, "", None, None, staff_id)
        for s in ordinances.STAGES[1:ordinances.STAGES.index(stage) + 1]:
            ordinances.change_stage(oid, s, "2026-01-15", "", staff_id)
        ids[number] = oid
    for i, name in enumerate(("Sample Person A", "Sample Person B", "Sample Person C"), 1):
        violations.add(ids["12"], f"DEMO-{i:03d}", name, (today_ph() - timedelta(days=i * 20)).isoformat(), "Sample location", "Sample offense", pnp_id)
    code = feedback.submit("", "Sample question: when will the curfew ordinance take effect? (demo data)", 1, None)
    print(f"  sample feedback reference code: {code}")
    print("Demo data added. Remove it before real use (delete instance/sb_magallanes.db and start again).")
    for username, pw in created:
        print(f"  demo account: {username} / {pw}  (you must change it at first sign-in)")


if __name__ == "__main__":
    args = sys.argv[1:]
    with app.app_context():
        if args[:1] == ["create-user"] and len(args) == 4:
            create_user(*args[1:])
        elif args[:1] == ["reset-password"] and len(args) == 2:
            reset_password(args[1])
        elif args[:1] == ["seed-demo"]:
            seed_demo()
        else:
            print(__doc__)
