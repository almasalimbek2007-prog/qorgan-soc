from app.models.user import UserRole
from tests.conftest import PASSWORD


def test_health(client):
    assert client.get("/api/v1/health").json() == {"status": "ok", "database": "ok"}


def test_login_success_and_me(client, make_user, login):
    make_user("analyst1", UserRole.analyst)
    headers = login("analyst1")
    r = client.get("/api/v1/auth/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "analyst1" and body["role"] == "analyst"
    assert "password" not in str(body).lower()


def test_login_wrong_password_generic_message(client, make_user):
    make_user("bob")
    wrong = client.post("/api/v1/auth/login", json={"username": "bob", "password": "nope"})
    unknown = client.post("/api/v1/auth/login", json={"username": "ghost", "password": "nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # no username enumeration


def test_account_lockout_after_failures(client, make_user):
    make_user("victim")
    for _ in range(3):  # MAX_FAILED_LOGINS=3 in tests
        client.post("/api/v1/auth/login", json={"username": "victim", "password": "bad"})
    r = client.post("/api/v1/auth/login", json={"username": "victim", "password": PASSWORD})
    assert r.status_code == 401  # correct password refused while locked


def test_inactive_user_cannot_login(client, make_user, login, db):
    make_user("admin1", UserRole.admin)
    u = make_user("temp")
    h = login("admin1")
    assert client.patch(f"/api/v1/users/{u.id}", json={"is_active": False}, headers=h).status_code == 200
    r = client.post("/api/v1/auth/login", json={"username": "temp", "password": PASSWORD})
    assert r.status_code == 401


def test_protected_endpoints_require_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_input_validation(client):
    r = client.post("/api/v1/auth/login", json={"username": "a", "password": ""})
    assert r.status_code == 422


def test_security_headers(client):
    r = client.get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
