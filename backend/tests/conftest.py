"""Test fixtures. Requires a dedicated PostgreSQL test database in TEST_DATABASE_URL.

The schema is built with Alembic migrations (so migrations are tested too) and every
table is truncated between tests.
"""
import os

import pytest

TEST_DB = os.environ.get("TEST_DATABASE_URL")
if not TEST_DB:
    pytest.exit("Set TEST_DATABASE_URL to a disposable PostgreSQL database", returncode=2)

os.environ["DATABASE_URL"] = TEST_DB
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-123456")
os.environ.setdefault("MAX_FAILED_LOGINS", "3")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import UserRole  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services.user_service import create_user  # noqa: E402

PASSWORD = "Str0ng!Passw0rd"


def _alembic_cfg() -> Config:
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _schema():
    cfg = _alembic_cfg()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, security_events, alerts, alert_events, incidents, incident_notes, ip_watchlist, audit_log, notification_settings RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_user(db):
    def _make(username: str, role: UserRole = UserRole.viewer, password: str = PASSWORD):
        return create_user(
            db, UserCreate(username=username, email=f"{username}@example.com", password=password, role=role)
        )

    return _make


@pytest.fixture
def login(client):
    def _login(username: str, password: str = PASSWORD) -> dict[str, str]:
        r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
        assert r.status_code == 200, r.text
        # The platform records its own logins as security events; remove them so each test
        # only sees the events it ingests (covered separately in test_detection).
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM alerts WHERE host = 'qorgan-soc'"))
            conn.execute(text("DELETE FROM security_events WHERE source = 'qorgan-auth'"))
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _login
