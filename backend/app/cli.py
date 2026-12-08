"""Bootstrap helper: create the first admin account.

Usage:  python -m app.cli create-admin <username> <email>
        python -m app.cli seed-demo            (load sample-data/ demo events)
        python -m app.cli bootstrap            (deploy: admin from ADMIN_USERNAME/ADMIN_EMAIL/ADMIN_PASSWORD
                                                if no users exist; demo data if SEED_DEMO=true)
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
    if argv[1:] == ["seed-demo"]:
        from app.services.seed import seed_demo

        with SessionLocal() as db:
            print("Demo data:", seed_demo(db).model_dump())
        return 0
    if argv[1:] == ["bootstrap"]:
        return bootstrap()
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


def bootstrap() -> int:
    """Idempotent first-start setup for hosted deployments."""
    from sqlalchemy import func, select

    from app.models.user import User
    from app.services.seed import seed_demo

    with SessionLocal() as db:
        if not db.scalar(select(func.count()).select_from(User)):
            password = os.environ.get("ADMIN_PASSWORD", "")
            if not password:
                print("bootstrap: no users and ADMIN_PASSWORD not set - create an admin with create-admin")
            else:
                try:
                    data = UserCreate(username=os.environ.get("ADMIN_USERNAME", "admin"),
                                      email=os.environ.get("ADMIN_EMAIL", "admin@example.com"),
                                      password=password, role=UserRole.admin)
                except ValidationError as e:
                    print(f"bootstrap: ADMIN_* invalid ({e.error_count()} errors) - password needs 12+ chars, "
                          "upper, lower, digit, symbol")
                    return 0  # do not block the API from starting
                create_user(db, data)
                print(f"bootstrap: admin '{data.username}' created")
        if os.environ.get("SEED_DEMO", "").lower() == "true":
            print("bootstrap: demo data", seed_demo(db).model_dump())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
