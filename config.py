"""Central settings and constants. Edit values here, not in the other files."""
import os
from datetime import timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = Path(os.environ.get("SBM_INSTANCE", BASE_DIR / "instance"))
DB_PATH = INSTANCE_DIR / "sb_magallanes.db"
UPLOAD_DIR = INSTANCE_DIR / "uploads"
BACKUP_DIR = INSTANCE_DIR / "backups"
SECRET_KEY_FILE = INSTANCE_DIR / "secret.key"

SITE_NAME = "Sangguniang Bayan ng Magallanes"
SITE_SHORT = "SB Magallanes"

# Philippines has no daylight saving time, so a fixed UTC+8 offset is correct.
PH_TZ = timezone(timedelta(hours=8))

# Legislative stages, in order (same as the Figma stage tracker).
STAGES = [
    "Filing",
    "Committee Review",
    "First Reading",
    "Second Reading",
    "Third/Final Reading",
    "Approval",
    "Publication",
]
PUBLISHED_STAGE = "Publication"  # an ordinance is "Already Passed" once it reaches this stage

# Roles
ROLE_ADMIN = "system_admin"
ROLE_STAFF = "sb_staff"
ROLE_ENCODER = "pnp_encoder"
ROLE_LABELS = {
    ROLE_ADMIN: "System Admin",
    ROLE_STAFF: "SB Staff",
    ROLE_ENCODER: "PNP Violation Encoder",
}

# Uploads
MAX_UPLOAD_MB = 15
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}

# Sign-in protection
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_MINUTES = 15
MIN_PASSWORD_LENGTH = 8

# Backups
BACKUP_KEEP = 30  # newest backups to keep

# Saved replies staff can start from in the Feedback inbox (edit freely).
FEEDBACK_TEMPLATES = [
    ("Ordinance still under discussion",
     "Magandang araw po! Ang ordinansang tinatanong ninyo ay pinag-uusapan pa ng Sangguniang Bayan, kaya hindi pa ito "
     "ipinatutupad. Maaari ninyong sundan ang progreso nito sa Search Ordinances ng website na ito. Salamat po sa tanong!"),
    ("How to request a copy",
     "Magandang araw po! Maaari po kayong humingi ng kopya ng ordinansa sa Sangguniang Bayan Office, Municipal Hall, "
     "Magallanes, Cavite, tuwing Lunes hanggang Biyernes. Kung na-publish na ito, maaari rin itong i-download sa "
     "page ng ordinansa sa website na ito. Salamat po!"),
    ("We will get back to you",
     "Magandang araw po! Natanggap po namin ang inyong tanong at inaalam pa po namin ang sagot. Babalikan po namin "
     "kayo dito. Gamitin lang po ang parehong reference code. Salamat po!"),
]
