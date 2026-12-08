from datetime import datetime, timedelta, timezone

from app.models.user import UserRole
from tests.helpers import ev, failures


def _setup(client, make_user, login):
    make_user("analyst1", UserRole.analyst)
    h = login("analyst1")
    items = failures(15, ip="203.0.113.50", user="root") + [
        ev("login_success", 2, ip="203.0.113.50", user="root"),
        ev("login_success", 3, ip="10.0.0.8", user="aliya", host="srv2", os_type="windows"),
    ]
    client.post("/api/v1/ingest/events", json=items, headers=h)
    return h


def test_event_search_filters(client, make_user, login):
    h = _setup(client, make_user, login)
    get = lambda **p: client.get("/api/v1/events", params=p, headers=h).json()  # noqa: E731
    assert get()["total"] == 17
    assert get(event_type="login_success")["total"] == 2
    assert get(src_ip="203.0.113.0/24")["total"] == 16
    assert get(os_type="windows")["total"] == 1
    assert get(username="aliya", host="srv2")["total"] == 1
    assert get(q="success")["total"] == 2
    assert get(q="%")["total"] == 0  # LIKE wildcards are escaped
    page = get(limit=5, offset=5, order="asc")
    assert len(page["items"]) == 5 and page["offset"] == 5
    assert client.get("/api/v1/events", params={"src_ip": "1.2.3"}, headers=h).status_code == 422
    assert client.get("/api/v1/events", params={"limit": 10000}, headers=h).status_code == 422
    eid = get(limit=1)["items"][0]["id"]
    assert "raw" in client.get(f"/api/v1/events/{eid}", headers=h).json()


def test_ip_investigation(client, make_user, login):
    h = _setup(client, make_user, login)
    r = client.get("/api/v1/investigate/ip/203.0.113.50", headers=h).json()
    assert r["login_failures"] == 15 and r["login_successes"] == 1
    assert r["targeted_users"][0] == {"key": "root", "count": 16}
    assert r["risk_level"] == "critical" and r["risk_score"] >= 70
    assert {a["rule"] for a in r["alerts"]} >= {"BRUTE_FORCE", "BRUTE_FORCE_SUCCESS"}
    assert client.get("/api/v1/investigate/ip/10.0.0.8", headers=h).json()["scope"] == "private"
    assert client.get("/api/v1/investigate/ip/203.0.113.50", headers=h).json()["scope"].startswith("documentation")
    assert client.get("/api/v1/investigate/ip/not-an-ip", headers=h).status_code == 422


def test_watchlist_crud(client, make_user, login):
    h = _setup(client, make_user, login)
    r = client.post("/api/v1/watchlist", json={"network": "203.0.113.0/24", "reason": "bad range"}, headers=h)
    assert r.status_code == 201
    assert client.post("/api/v1/watchlist", json={"network": "203.0.113.0/24", "reason": "dup"},
                       headers=h).status_code == 409
    assert client.post("/api/v1/watchlist", json={"network": "203.0.113.5/24", "reason": "host bits"},
                       headers=h).status_code == 422
    inv = client.get("/api/v1/investigate/ip/203.0.113.50", headers=h).json()
    assert inv["watchlisted"] and inv["watchlist_reason"] == "bad range"
    assert client.delete(f"/api/v1/watchlist/{r.json()['id']}", headers=h).status_code == 204


def test_dashboard(client, make_user, login):
    make_user("analyst1", UserRole.analyst)
    h = login("analyst1")
    now = datetime.now(timezone.utc)
    items = [{**e, "timestamp": (now - timedelta(minutes=30) + timedelta(seconds=i)).isoformat()}
             for i, e in enumerate(failures(12))]
    client.post("/api/v1/ingest/events", json=items, headers=h)
    d = client.get("/api/v1/dashboard/summary", params={"hours": 24}, headers=h).json()
    assert d["events_total"] == 12 and d["login_failures"] == 12
    assert d["open_alerts"] >= 1 and d["open_alerts_by_severity"]["high"] >= 1
    assert d["top_source_ips"][0] == {"key": "203.0.113.50", "count": 12}
    assert sum(b["count"] for b in d["timeline"]) == 12 and len(d["timeline"]) in (24, 25)


def test_reports(client, make_user, login):
    h = _setup(client, make_user, login)
    p = {"date_from": "2026-12-01T00:00:00Z", "date_to": "2026-12-09T00:00:00Z"}
    r = client.get("/api/v1/reports/summary", params=p, headers=h).json()
    assert r["events_total"] == 17 and r["alerts_by_severity"]["critical"] == 1
    assert any("compromise" in x for x in r["recommendations"])
    csv = client.get("/api/v1/reports/alerts.csv", params=p, headers=h)
    assert csv.headers["content-type"].startswith("text/csv") and "BRUTE_FORCE" in csv.text
    html = client.get("/api/v1/reports/summary.html", params=p, headers=h)
    assert "Security Report" in html.text and "default-src 'none'" in html.headers["content-security-policy"]
    bad = client.get("/api/v1/reports/summary", params={"date_from": p["date_to"], "date_to": p["date_from"]},
                     headers=h)
    assert bad.status_code == 422


def test_html_report_escapes(client, make_user, login):
    make_user("analyst1", UserRole.analyst)
    h = login("analyst1")
    client.post("/api/v1/ingest/events", json=[ev("log_cleared", 0, ip=None, host="<script>x</script>")], headers=h)
    p = {"date_from": "2026-12-01T00:00:00Z", "date_to": "2026-12-09T00:00:00Z"}
    html = client.get("/api/v1/reports/summary.html", params=p, headers=h).text
    assert "<script>x" not in html and "&lt;script&gt;" in html
