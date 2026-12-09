import ipaddress

import pytest

from app.models.user import UserRole
from tests.test_notifications import _enable, sent  # noqa: F401  (fixture reuse)

DOC_NETS = [ipaddress.ip_network(n) for n in ("198.51.100.0/24", "203.0.113.0/24")]


def _admin(make_user, login):
    make_user("root", UserRole.admin)
    return login("root")


def test_demo_attack_admin_only(client, make_user, login):
    make_user("ana", UserRole.analyst)
    r = client.post("/api/v1/demo/attack", json={}, headers=login("ana"))
    assert r.status_code == 403
    assert client.post("/api/v1/demo/attack", json={"scenario": "nope"},
                       headers=_admin(make_user, login)).status_code == 422


@pytest.mark.parametrize("scenario, expected", [
    ("ssh_bruteforce", {"critical", "high"}),
    ("rdp_bruteforce", {"critical", "high"}),
    ("password_spray", {"high"}),
])
def test_demo_attack_creates_alerts_and_notifies(client, make_user, login, sent, scenario, expected):  # noqa: F811
    h = _admin(make_user, login)
    _enable(client, h)
    r = client.post("/api/v1/demo/attack", json={"scenario": scenario}, headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert any(ipaddress.ip_address(body["src_ip"]) in n for n in DOC_NETS)
    assert body["result"]["unparsed"] == 0 and body["alerts"]
    assert expected <= {a["severity"] for a in body["alerts"]}
    assert all("username" in a and "host" in a for a in body["alerts"])
    assert len(sent) == 1 and body["src_ip"] in sent[0][1]
    logs = client.get("/api/v1/audit", headers=h).json()
    items = logs["items"] if isinstance(logs, dict) else logs
    assert any(i["action"] == "demo.attack" for i in items)
