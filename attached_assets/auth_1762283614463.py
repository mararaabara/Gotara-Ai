# scripts/auth.py
import os
from werkzeug.security import generate_password_hash, check_password_hash

# Configure via env vars for security
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD_HASH = os.environ.get(
    "ADMIN_PASSWORD_HASH",
    generate_password_hash("change-this-password")
)

def verify_admin(email: str, password: str) -> bool:
    if email.strip().lower() != ADMIN_EMAIL.strip().lower():
        return False
    return check_password_hash(ADMIN_PASSWORD_HASH, password)