"""Admin helper.  Usage:  python -m app.manage promote someone@example.com
The person must already have registered. Admin is never granted through the public API."""

import sys

from sqlalchemy import select

from .database import SessionLocal
from .models import User


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("promote", "demote"):
        print("usage: python -m app.manage promote|demote <email>")
        return 2
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == sys.argv[2].lower()))
        if not user:
            print("No such user. Register first.")
            return 1
        user.role = "admin" if sys.argv[1] == "promote" else "user"
        db.commit()
        print(f"{user.email} is now {user.role}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
