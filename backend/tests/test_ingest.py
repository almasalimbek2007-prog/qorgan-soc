from pathlib import Path

from app.core.config import get_settings
from app.models.user import UserRole
from tests.helpers import ev

KEY = "k" * 40
SAMPLES = Path(__file__).resolve().parents[2] / "sample-data"


def _key(monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_api_key", KEY)
    return {"X-API-Key": KEY}


def test_ingest_requires_auth(client, monkeypatch):
    _key(monkeypatch)
    assert client.post("/api/v1/ingest/events", json=[ev("login_failure")]).status_code == 401
    r = client.post("/api/v1/ingest/events", json=[ev("login_failure")], headers={"X-API-Key": "wrong" * 10})
    assert r.status_code == 401


def test_ingest_key_disabled_when_empty(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "ingest_api_key", "")
    r = client.post("/api/v1/ingest/events", json=[ev("login_failure")], headers={"X-API-Key": ""})
    assert r.status_code == 401


def test_viewer_cannot_ingest_but_analyst_can(client, make_user, login):
    make_user("viewer1")
    make_user("analyst1", UserRole.analyst)
    assert client.post("/api/v1/ingest/events", json=[ev("login_failure")], headers=login("viewer1")).status_code == 403
    r = client.post("/api/v1/ingest/events", json=[ev("login_failure")], headers=login("analyst1"))
    assert r.status_code == 200 and r.json()["stored"] == 1


def test_ingest_validation(client, monkeypatch):
    h = _key(monkeypatch)
    bad = [ev("login_failure", src_ip="999.1.1.1"), ev("hacking"), ev("login_failure", host=""),
           {**ev("login_failure"), "extra_field": 1}, ev("login_failure", source="bad source!")]
    for item in bad:
        assert client.post("/api/v1/ingest/events", json=[item], headers=h).status_code == 422, item
    assert client.post("/api/v1/ingest/linux", json={"host": "h", "lines": []}, headers=h).status_code == 422
    big = {"host": "h", "lines": ["x"] * 1001}
    assert client.post("/api/v1/ingest/linux", json=big, headers=h).status_code == 422


def test_linux_ingest_is_idempotent(client, monkeypatch):
    h = _key(monkeypatch)
    lines = ["Dec  8 10:00:00 web sshd[1]: Failed password for root from 203.0.113.1 port 1 ssh2",
             "Dec  8 10:00:00 web CRON[2]: noise"]
    r1 = client.post("/api/v1/ingest/linux", json={"host": "web", "lines": lines}, headers=h).json()
    assert r1 == {"received": 2, "stored": 1, "duplicates": 0, "unparsed": 1, "alerts_created": 0}
    r2 = client.post("/api/v1/ingest/linux", json={"host": "web", "lines": lines}, headers=h).json()
    assert r2["stored"] == 0 and r2["duplicates"] == 1


def test_wazuh_single_and_list(client, monkeypatch):
    h = _key(monkeypatch)
    alert = {"id": "99.1", "timestamp": "2026-12-08T10:00:00+0000", "agent": {"name": "a"},
             "rule": {"id": "100", "level": 13, "description": "critical thing", "groups": []}}
    r = client.post("/api/v1/ingest/wazuh", json=alert, headers=h).json()
    assert r["stored"] == 1 and r["alerts_created"] == 1  # level 13 -> WAZUH_HIGH critical
    assert client.post("/api/v1/ingest/wazuh", json=[alert], headers=h).json()["duplicates"] == 1


def test_seed_demo_dataset(db):
    from app.services.seed import seed_demo

    res = seed_demo(db, SAMPLES)
    assert res.stored == res.received > 90 and res.alerts_created >= 10
    again = seed_demo(db, SAMPLES)  # idempotent: every event has an external_id
    assert again.stored == 0 and again.duplicates == res.stored
