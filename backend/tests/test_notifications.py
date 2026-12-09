import pytest

from app.core.config import get_settings
from app.models.user import UserRole
from app.services import notify
from tests.helpers import ev, failures


class SyncPool:
    def submit(self, fn):
        fn()


@pytest.fixture
def sent(monkeypatch):
    msgs: list[tuple[str, str]] = []
    monkeypatch.setattr(get_settings(), "telegram_bot_token", "123:fake-token")
    monkeypatch.setattr(get_settings(), "public_url", "https://soc.example.com")
    monkeypatch.setattr(notify, "_pool", SyncPool())
    monkeypatch.setattr(notify, "send_message", lambda chat, text: msgs.append((chat, text)))
    return msgs


def _admin(client, make_user, login):
    make_user("root", UserRole.admin)
    return login("root")


def _enable(client, h, sev="high"):
    r = client.put("/api/v1/notifications/telegram", json={"enabled": True, "chat_id": "-100123", "min_severity": sev},
                   headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_settings_admin_only_and_validation(client, make_user, login, sent):
    h = _admin(client, make_user, login)
    make_user("ana", UserRole.analyst)
    assert client.get("/api/v1/notifications/telegram", headers=login("ana")).status_code == 403
    assert client.get("/api/v1/notifications/telegram", headers=h).json()["token_configured"] is True
    bad = client.put("/api/v1/notifications/telegram", json={"enabled": True, "chat_id": "abc;rm"}, headers=h)
    assert bad.status_code == 422
    assert client.put("/api/v1/notifications/telegram", json={"enabled": True}, headers=h).status_code == 422
    out = _enable(client, h)
    assert out["enabled"] and out["chat_id"] == "-100123" and "token" not in str(out).replace("token_configured", "")


def test_high_alert_sends_one_batched_message(client, make_user, login, sent):
    h = _admin(client, make_user, login)
    _enable(client, h)
    client.post("/api/v1/ingest/events", json=failures(15) + [ev("login_success", 2)], headers=h)
    assert len(sent) == 1  # one message for the whole batch
    chat, text = sent[0]
    assert chat == "-100123"
    assert "ӨТЕ ҚАУІПТІ" in text and "BRUTE_FORCE_SUCCESS" in text and "кіріп кетті" in text
    assert "https://soc.example.com/alerts/" in text


def test_below_threshold_and_disabled_send_nothing(client, make_user, login, sent):
    h = _admin(client, make_user, login)
    _enable(client, h, sev="critical")
    client.post("/api/v1/ingest/events", json=failures(12), headers=h)  # high only
    assert sent == []
    client.put("/api/v1/notifications/telegram", json={"enabled": False, "chat_id": "-100123"}, headers=h)
    client.post("/api/v1/ingest/events", json=[ev("log_cleared", 9, ip=None)], headers=h)  # critical
    assert sent == []


def test_escalation_notifies(client, make_user, login, db, sent):
    from app.models.watchlist import WatchlistEntry
    db.add(WatchlistEntry(network="192.0.2.0/24", reason="intel"))
    db.commit()
    h = _admin(client, make_user, login)
    _enable(client, h, sev="high")
    client.post("/api/v1/ingest/events", json=[ev("login_failure", 0, ip="192.0.2.9", user="aliya")], headers=h)
    assert sent == []  # medium
    client.post("/api/v1/ingest/events", json=[ev("login_success", 1, ip="192.0.2.9", user="aliya")], headers=h)
    assert len(sent) == 1 and "күшейді" in sent[0][1]


def test_attacker_text_is_escaped(client, make_user, login, sent):
    h = _admin(client, make_user, login)
    _enable(client, h)
    evil = '<a href="http://evil">x</a>'
    client.post("/api/v1/ingest/events", json=[ev("log_cleared", 0, ip=None, user=evil, host="<b>h</b>")], headers=h)
    text = sent[0][1]
    assert evil not in text and "&lt;a href=&quot;http://evil&quot;&gt;" in text and "<b>h</b>" not in text


def test_telegram_failure_does_not_break_ingest(client, make_user, login, sent, monkeypatch):
    h = _admin(client, make_user, login)
    _enable(client, h)

    def boom(chat, text):
        raise notify.TelegramError("down")

    monkeypatch.setattr(notify, "send_message", boom)
    r = client.post("/api/v1/ingest/events", json=[ev("log_cleared", 0, ip=None)], headers=h)
    assert r.status_code == 200 and r.json()["alerts_created"] == 1


def test_no_token_means_no_send(client, make_user, login, sent, monkeypatch):
    h = _admin(client, make_user, login)
    _enable(client, h)
    monkeypatch.setattr(get_settings(), "telegram_bot_token", "")
    client.post("/api/v1/ingest/events", json=[ev("log_cleared", 0, ip=None)], headers=h)
    assert sent == []
    assert client.get("/api/v1/notifications/telegram/chats", headers=h).status_code == 502


def test_discover_and_test_endpoints(client, make_user, login, sent, monkeypatch):
    h = _admin(client, make_user, login)
    monkeypatch.setattr(notify, "telegram_api", lambda method, payload=None: [
        {"message": {"chat": {"id": 555, "type": "private", "first_name": "Almas"}}},
        {"my_chat_member": {"chat": {"id": -100777, "type": "group", "title": "SOC team"}}}])
    chats = client.get("/api/v1/notifications/telegram/chats", headers=h).json()
    assert {c["chat_id"] for c in chats} == {"555", "-100777"}
    assert client.post("/api/v1/notifications/telegram/test", headers=h).status_code == 422  # no chat yet
    _enable(client, h)
    assert client.post("/api/v1/notifications/telegram/test", headers=h).json() == {"sent": True}
    assert "жұмыс істейді" in sent[-1][1]


def test_token_never_in_error_message(monkeypatch):
    monkeypatch.setattr(get_settings(), "telegram_bot_token", "999:SECRET-TOKEN-VALUE")

    def fail(*a, **k):
        import urllib.error
        raise urllib.error.URLError("no network")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(notify.TelegramError) as exc:
        notify.telegram_api("getMe")
    assert "SECRET" not in str(exc.value)


def test_message_language_follows_admin_choice(client, make_user, login, sent):
    h = _admin(client, make_user, login)
    assert _enable(client, h)["language"] == "kk"  # default
    make_user("ana", UserRole.analyst)
    assert client.put("/api/v1/notifications/telegram/language", json={"language": "en"},
                      headers=login("ana")).status_code == 403
    assert client.put("/api/v1/notifications/telegram/language", json={"language": "ru"}, headers=h).status_code == 422

    r = client.put("/api/v1/notifications/telegram/language", json={"language": "en"}, headers=h)
    assert r.status_code == 200 and r.json()["language"] == "en"
    client.post("/api/v1/ingest/events", json=failures(15) + [ev("login_success", 2)], headers=h)
    text = sent[-1][1]
    assert "CRITICAL" in text and "Successful login after brute-force" in text and "ӨТЕ ҚАУІПТІ" not in text
    client.post("/api/v1/notifications/telegram/test", headers=h)
    assert "are working" in sent[-1][1]

    client.put("/api/v1/notifications/telegram/language", json={"language": "kk"}, headers=h)
    client.post("/api/v1/notifications/telegram/test", headers=h)
    assert "жұмыс істейді" in sent[-1][1]
    actions = [a["action"] for a in client.get("/api/v1/audit", headers=h).json()]
    assert actions.count("notifications.telegram.language") == 2
