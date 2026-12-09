from sqlalchemy import select

from app.models.alert import Alert
from app.models.user import UserRole
from tests.helpers import ev, failures


def _setup(client, make_user, login):
    make_user("analyst1", UserRole.analyst)
    make_user("viewer1")
    h = login("analyst1")
    client.post("/api/v1/ingest/events", json=failures(12) + [ev("log_cleared", 3, ip=None)], headers=h)
    return h, login("viewer1")


def test_alert_list_filter_and_detail(client, make_user, login):
    h, hv = _setup(client, make_user, login)
    page = client.get("/api/v1/alerts", params={"severity": ["critical"]}, headers=hv).json()
    assert page["total"] == 1 and page["items"][0]["rule"] == "LOG_CLEARED"
    bf = client.get("/api/v1/alerts", params={"rule": "BRUTE_FORCE"}, headers=hv).json()["items"][0]
    detail = client.get(f"/api/v1/alerts/{bf['id']}", headers=hv).json()
    assert len(detail["events"]) == 12
    assert client.get("/api/v1/alerts", params={"rule": "x;drop"}, headers=hv).status_code == 422


def test_viewer_cannot_modify(client, make_user, login):
    h, hv = _setup(client, make_user, login)
    assert client.patch("/api/v1/alerts/1", json={"status": "resolved"}, headers=hv).status_code == 403
    assert client.post("/api/v1/incidents", json={"title": "x" * 5}, headers=hv).status_code == 403


def test_assign_alert_validation(client, db, make_user, login):
    h, _ = _setup(client, make_user, login)
    viewer_id = client.get("/api/v1/auth/me", headers=login("viewer1")).json()["id"]
    aid = client.get("/api/v1/alerts", headers=h).json()["items"][0]["id"]
    assert client.patch(f"/api/v1/alerts/{aid}", json={"assignee_id": viewer_id}, headers=h).status_code == 422
    me = client.get("/api/v1/auth/me", headers=h).json()["id"]
    r = client.patch(f"/api/v1/alerts/{aid}", json={"assignee_id": me, "status": "acknowledged"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "acknowledged"
    assert client.patch(f"/api/v1/alerts/{aid}", json={"status": "bogus"}, headers=h).status_code == 422


def test_incident_lifecycle(client, db, make_user, login):
    h, hv = _setup(client, make_user, login)
    ids = [a["id"] for a in client.get("/api/v1/alerts", headers=h).json()["items"]]
    r = client.post("/api/v1/incidents", json={"title": "Attack on srv1", "alert_ids": ids}, headers=h)
    assert r.status_code == 201, r.text
    inc = r.json()
    assert inc["severity"] == "critical" and inc["alert_count"] == len(ids)  # inherits highest severity
    iid = inc["id"]
    assert client.post(f"/api/v1/incidents/{iid}/notes", json={"body": "Blocked IP on firewall"},
                       headers=h).status_code == 201
    r = client.patch(f"/api/v1/incidents/{iid}", json={"status": "resolved"}, headers=h)
    assert r.json()["closed_at"] is not None
    detail = client.get(f"/api/v1/incidents/{iid}", headers=hv).json()
    assert len(detail["notes"]) == 1 and all(a["status"] == "resolved" for a in detail["alerts"])
    db.expire_all()
    assert all(a.incident_id == iid for a in db.scalars(select(Alert)))
    lst = client.get("/api/v1/incidents", params={"status": ["resolved"]}, headers=hv).json()
    assert lst["total"] == 1


def test_incident_unknown_alert(client, make_user, login):
    h, _ = _setup(client, make_user, login)
    r = client.post("/api/v1/incidents", json={"title": "Bad", "alert_ids": [999]}, headers=h)
    assert r.status_code == 422


def test_audit_trail(client, make_user, login):
    make_user("root", UserRole.admin)
    h = login("root")
    client.post("/api/v1/ingest/events", json=failures(10), headers=h)
    aid = client.get("/api/v1/alerts", headers=h).json()["items"][0]["id"]
    client.patch(f"/api/v1/alerts/{aid}", json={"status": "resolved"}, headers=h)
    actions = [a["action"] for a in client.get("/api/v1/audit", headers=h).json()]
    assert "alert.update" in actions and "auth.login" in actions


def test_bulk_status_one_request(client, make_user, login):
    h, hv = _setup(client, make_user, login)
    ids = [a["id"] for a in client.get("/api/v1/alerts", headers=hv).json()["items"]]
    assert len(ids) >= 2
    url = "/api/v1/alerts/bulk-status"
    assert client.post(url, json={"ids": ids, "status": "resolved"}, headers=hv).status_code == 403
    assert client.post(url, json={"ids": [], "status": "resolved"}, headers=h).status_code == 422
    assert client.post(url, json={"ids": ids, "status": "bogus"}, headers=h).status_code == 422
    assert client.post(url, json={"ids": [*ids, 999999], "status": "resolved"}, headers=h).status_code == 422
    r = client.post(url, json={"ids": ids + ids, "status": "false_positive"}, headers=h)
    assert r.status_code == 200 and r.json() == {"updated": len(ids)}
    items = client.get("/api/v1/alerts", headers=hv).json()["items"]
    assert {a["status"] for a in items} == {"false_positive"}
