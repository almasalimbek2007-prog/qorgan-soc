from sqlalchemy import select

from app.models.alert import Alert
from app.models.watchlist import WatchlistEntry
from app.models.user import UserRole
from tests.helpers import ev, failures


def _ingest(client, h, items):
    r = client.post("/api/v1/ingest/events", json=items, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _rules(db):
    db.expire_all()
    return {a.rule: a for a in db.scalars(select(Alert))}


def _h(make_user, login):
    make_user("analyst1", UserRole.analyst)
    return login("analyst1")


def test_below_threshold_no_alert(client, db, make_user, login):
    _ingest(client, _h(make_user, login), failures(9))
    assert "BRUTE_FORCE" not in _rules(db)


def test_brute_force_single_aggregated_alert(client, db, make_user, login):
    h = _h(make_user, login)
    res = _ingest(client, h, failures(25))
    alerts = _rules(db)
    bf = alerts["BRUTE_FORCE"]
    assert res["alerts_created"] == 1  # one alert, not 16
    assert bf.severity.value == "high" and bf.event_count == 25 and bf.mitre_technique == "T1110.001"
    assert str(bf.src_ip) == "203.0.113.50"


def test_failures_outside_window_do_not_trigger(client, db, make_user, login):
    # 12 failures spread over 60 min (> 5 min window)
    _ingest(client, _h(make_user, login), failures(12, step=5))
    assert "BRUTE_FORCE" not in _rules(db)


def test_success_after_brute_force_is_critical(client, db, make_user, login):
    h = _h(make_user, login)
    _ingest(client, h, failures(6, user="deploy") + [ev("login_success", 1, user="deploy")])
    a = _rules(db)["BRUTE_FORCE_SUCCESS"]
    assert a.severity.value == "critical" and a.username == "deploy" and a.event_count == 7


def test_password_spray(client, db, make_user, login):
    items = [ev("login_failure", i * 0.5, user=f"user{i}") for i in range(6)]
    _ingest(client, _h(make_user, login), items)
    assert _rules(db)["PASSWORD_SPRAY"].severity.value == "high"


def test_account_targeted_from_many_ips(client, db, make_user, login):
    items = [ev("login_failure", i, ip=f"198.51.100.{i}", user="aliya") for i in range(5)]
    _ingest(client, _h(make_user, login), items)
    assert _rules(db)["ACCOUNT_TARGETED"].severity.value == "medium"


def test_off_hours_login(client, db, make_user, login):
    # 21:00 UTC = 02:00 Asia/Almaty
    _ingest(client, _h(make_user, login), [ev("login_success", 15 * 60, ip="10.0.0.5", user="aliya")])
    assert _rules(db)["OFF_HOURS_LOGIN"].severity.value == "medium"


def test_business_hours_login_no_alert(client, db, make_user, login):
    _ingest(client, _h(make_user, login), [ev("login_success", 0, ip="10.0.0.5", user="aliya")])
    assert _rules(db) == {}


def test_new_external_source(client, db, make_user, login):
    h = _h(make_user, login)
    _ingest(client, h, [ev("login_success", 0, ip="10.0.0.5", user="aliya"),
                        ev("login_success", 10, ip="10.0.0.6", user="aliya"),  # internal: ignored
                        ev("login_success", 20, ip="198.51.100.77", user="aliya")])
    rules = _rules(db)
    assert rules["NEW_SOURCE_LOGIN"].event_count == 1 and str(rules["NEW_SOURCE_LOGIN"].src_ip) == "198.51.100.77"


def test_watchlist_cidr(client, db, make_user, login):
    db.add(WatchlistEntry(network="192.0.2.0/24", reason="test intel"))
    db.commit()
    h = _h(make_user, login)
    _ingest(client, h, [ev("login_failure", 0, ip="192.0.2.33", user="aliya")])
    assert _rules(db)["WATCHLIST_IP"].severity.value == "medium"
    _ingest(client, h, [ev("login_success", 1, ip="192.0.2.33", user="aliya")])
    a = _rules(db)["WATCHLIST_IP"]  # same alert escalated
    assert a.severity.value == "high" and a.title.startswith("Login from") and a.event_count == 2


def test_static_rules(client, db, make_user, login):
    _ingest(client, _h(make_user, login), [ev("log_cleared", 0, ip=None), ev("account_created", 1, ip=None),
                                           ev("group_membership_change", 2, ip=None)])
    rules = _rules(db)
    assert rules["LOG_CLEARED"].severity.value == "critical"
    assert rules["ACCOUNT_CREATED"].severity.value == "medium"
    assert rules["PRIV_GROUP_CHANGE"].severity.value == "high"


def test_resolved_alert_not_reused(client, db, make_user, login):
    h = _h(make_user, login)
    _ingest(client, h, failures(10))
    bf = _rules(db)["BRUTE_FORCE"]
    assert client.patch(f"/api/v1/alerts/{bf.id}", json={"status": "resolved"}, headers=h).status_code == 200
    _ingest(client, h, failures(10, start=1.5))
    assert db.scalar(select(Alert).where(Alert.rule == "BRUTE_FORCE", Alert.status == "new")) is not None


def test_platform_login_bruteforce_detected(client, db, make_user):
    """Failed logins to QORGAN itself become events (TestClient IP is not valid -> no src_ip)."""
    make_user("someone")
    for _ in range(3):
        client.post("/api/v1/auth/login", json={"username": "someone", "password": "bad"})
    from app.models.event import SecurityEvent
    db.expire_all()
    evs = list(db.scalars(select(SecurityEvent).where(SecurityEvent.source == "qorgan-auth")))
    assert len(evs) == 3 and all(e.event_type.value == "login_failure" for e in evs)


def test_off_hours_ignores_windows_system_accounts(db):
    from app.services.detection.engine import is_system_account
    assert is_system_account("SYSTEM") and is_system_account("DWM-1") and is_system_account("LAPTOP-7$")
    assert is_system_account(None) and not is_system_account("aigerim") and not is_system_account("Administrator")
