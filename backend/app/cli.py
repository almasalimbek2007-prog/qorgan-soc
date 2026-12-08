"""Bootstrap helper: create the first admin account.

Usage:  python -m app.cli create-admin <username> <email>
The password is read from ADMIN_PASSWORD env var or asked interactively (never a CLI arg,
so it does not end up in shell history).
"""
import getpass
import os
import sys

from pydantic import ValidationError

from app.db.session import SessionLocal
from app.models.user import UserRole
from app.schemas.user import UserCreate
from app.services.user_service import UserAlreadyExistsError, create_user


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[1] != "create-admin":
        print(__doc__)
        return 2
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Admin password: ")
    try:
        data = UserCreate(username=argv[2], email=argv[3], password=password, role=UserRole.admin)
    except ValidationError as e:
        print(f"Invalid input: {e}")
        return 1
    with SessionLocal() as db:
        try:
            user = create_user(db, data)
        except UserAlreadyExistsError:
            print("User already exists")
            return 1
    print(f"Admin '{user.username}' created (id={user.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
