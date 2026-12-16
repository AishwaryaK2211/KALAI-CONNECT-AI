"""Change the platform admin's password (stored only as a bcrypt hash). Run it in your own terminal.

Usage (from the backend folder):
    python -m scripts.set_admin_password                 # prompts twice, input hidden
    python -m scripts.set_admin_password --update-env    # also writes ADMIN_BOOTSTRAP_PASSWORD in backend/.env
    python -m scripts.set_admin_password --email someone@example.org

On a server without a terminal, put the new password in the KALAI_NEW_ADMIN_PASSWORD environment variable for this
one command (then clear it). The password is never printed or logged.
"""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
from pathlib import Path

PUBLISHED = {"KalaiAdmin!2026#Secure", "KalaiDemo2026!"}


def password_problems(pw: str) -> list[str]:
    problems = []
    if len(pw) < 12:
        problems.append("use at least 12 characters")
    classes = sum(bool(re.search(p, pw)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
    if classes < 3:
        problems.append("mix at least 3 of: lowercase, uppercase, digits, symbols")
    if pw in PUBLISHED:
        problems.append("this password is published in the project files")
    return problems


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.core.config import get_settings
    from app.core.security import hash_password
    from app.db.session import SessionLocal
    import app.db.base  # noqa: F401
    from app.models.models import User

    ap = argparse.ArgumentParser()
    ap.add_argument("--email", default=None, help="admin email (default: ADMIN_BOOTSTRAP_EMAIL)")
    ap.add_argument("--update-env", action="store_true", help="also set ADMIN_BOOTSTRAP_PASSWORD in backend/.env")
    a = ap.parse_args(argv)
    email = a.email or get_settings().ADMIN_BOOTSTRAP_EMAIL

    pw = os.environ.get("KALAI_NEW_ADMIN_PASSWORD")
    if not pw:
        pw = getpass.getpass(f"New password for {email}: ")
        if pw != getpass.getpass("Repeat it: "):
            print("Passwords did not match. Nothing changed.")
            return 1
    problems = password_problems(pw)
    if problems:
        print("Password not accepted: " + "; ".join(problems) + ". Nothing changed.")
        return 1

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email, User.role == "admin").first()
        if not user:
            print(f"No admin account with email {email}. Nothing changed.")
            return 1
        user.password_hash = hash_password(pw)
        db.commit()
    finally:
        db.close()
    print(f"Admin password updated for {email}.")

    if a.update_env:
        env = Path(__file__).resolve().parents[1] / ".env"
        text = env.read_text(encoding="utf-8") if env.exists() else ""
        line = "ADMIN_BOOTSTRAP_PASSWORD=" + pw
        if re.search(r"(?m)^ADMIN_BOOTSTRAP_PASSWORD=", text):
            text = re.sub(r"(?m)^ADMIN_BOOTSTRAP_PASSWORD=.*$", lambda _: line, text)
        else:
            text = text.rstrip("\n") + "\n" + line + "\n"
        env.write_text(text, encoding="utf-8")
        print("backend/.env updated (ADMIN_BOOTSTRAP_PASSWORD). Restart the backend.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
