from app.models.user import UserRole

NEW_USER = {"username": "newbie", "email": "newbie@example.com", "password": "An0ther!Strong1", "role": "analyst"}


def test_admin_can_create_and_list_users(client, make_user, login):
    make_user("root", UserRole.admin)
    h = login("root")
    r = client.post("/api/v1/users", json=NEW_USER, headers=h)
    assert r.status_code == 201, r.text
    assert "password_hash" not in r.json()
    users = client.get("/api/v1/users", headers=h).json()
    assert {u["username"] for u in users} == {"root", "newbie"}


def test_duplicate_user_conflict(client, make_user, login):
    make_user("root", UserRole.admin)
    h = login("root")
    client.post("/api/v1/users", json=NEW_USER, headers=h)
    assert client.post("/api/v1/users", json=NEW_USER, headers=h).status_code == 409


def test_weak_password_rejected_by_api(client, make_user, login):
    make_user("root", UserRole.admin)
    r = client.post("/api/v1/users", json={**NEW_USER, "password": "password"}, headers=login("root"))
    assert r.status_code == 422


def test_analyst_and_viewer_cannot_manage_users(client, make_user, login):
    make_user("ana", UserRole.analyst)
    make_user("vic", UserRole.viewer)
    for name in ("ana", "vic"):
        h = login(name)
        assert client.get("/api/v1/users", headers=h).status_code == 403
        assert client.post("/api/v1/users", json=NEW_USER, headers=h).status_code == 403


def test_admin_cannot_demote_self(client, make_user, login):
    admin = make_user("root", UserRole.admin)
    r = client.patch(f"/api/v1/users/{admin.id}", json={"role": "viewer"}, headers=login("root"))
    assert r.status_code == 400


def test_role_escalation_via_unknown_role_rejected(client, make_user, login):
    make_user("root", UserRole.admin)
    r = client.post("/api/v1/users", json={**NEW_USER, "role": "superuser"}, headers=login("root"))
    assert r.status_code == 422
