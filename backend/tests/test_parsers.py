from datetime import datetime, timezone

from app.models.enums import EventType, OsType, Severity
from app.parsers.common import clean_ip, parse_datetime
from app.parsers.linux import parse_linux_line
from app.parsers.wazuh import parse_wazuh_alert, wazuh_level_to_severity
from app.parsers.windows import parse_windows_event
from app.services.severity import classify_event

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)


def test_linux_failed_password_invalid_user():
    ev = parse_linux_line("Dec  8 10:01:02 web1 sshd[123]: Failed password for invalid user oracle "
                          "from 203.0.113.9 port 4242 ssh2", "fallback", NOW)
    assert ev.event_type == EventType.login_failure
    assert (ev.username, ev.src_ip, ev.host, ev.os_type) == ("oracle", "203.0.113.9", "web1", OsType.linux)
    assert ev.timestamp == datetime(2026, 12, 8, 10, 1, 2, tzinfo=timezone.utc)
    assert ev.external_id and ev.external_id.startswith("lnx:")


def test_linux_accepted_and_iso_timestamp():
    ev = parse_linux_line("2026-12-08T09:00:00+05:00 db1 sshd[9]: Accepted publickey for aliya from "
                          "10.0.0.5 port 22 ssh2", "x", NOW)
    assert ev.event_type == EventType.login_success and ev.username == "aliya"
    assert ev.timestamp == datetime(2026, 12, 8, 4, 0, tzinfo=timezone.utc)


def test_linux_sudo_useradd_group_and_bare_line():
    sudo = parse_linux_line("Dec  8 10:00:00 h sudo[1]: bob : TTY=pts/0 ; PWD=/ ; USER=root ; COMMAND=/bin/ls", "h", NOW)
    assert sudo.event_type == EventType.sudo_command and sudo.username == "bob"
    add = parse_linux_line("Dec  8 10:00:00 h useradd[1]: new user: name=evil, UID=1001", "h", NOW)
    assert add.event_type == EventType.account_created and add.username == "evil"
    grp = parse_linux_line("Dec  8 10:00:00 h usermod[1]: add 'evil' to group 'sudo'", "h", NOW)
    assert grp.event_type == EventType.group_membership_change
    bare = parse_linux_line("sshd[77]: Failed password for root from 172.20.0.3 port 1 ssh2", "lab-target", NOW)
    assert bare.host == "lab-target" and bare.timestamp == NOW and bare.external_id is None


def test_linux_noise_ignored():
    assert parse_linux_line("Dec  8 10:00:00 h sshd[1]: Connection closed by 1.2.3.4 port 5", "h", NOW) is None
    assert parse_linux_line("Dec  8 10:00:00 h CRON[1]: (root) CMD (run-parts)", "h", NOW) is None
    assert parse_linux_line("", "h", NOW) is None


def test_windows_4625_nested_and_flat():
    nested = {"System": {"EventID": 4625, "Computer": "DC-01", "EventRecordID": 5,
                         "TimeCreated": {"SystemTime": "2026-12-08T10:00:00Z"}},
              "EventData": {"TargetUserName": "Administrator", "IpAddress": "192.0.2.7", "LogonType": "10"}}
    ev = parse_windows_event(nested)
    assert ev.event_type == EventType.login_failure and ev.username == "Administrator"
    assert ev.src_ip == "192.0.2.7" and "RDP" in ev.message and ev.external_id == "win:DC-01:5"
    flat = parse_windows_event({"EventID": "4624", "Computer": "WS", "TargetUserName": "aliya", "IpAddress": "-"})
    assert flat.event_type == EventType.login_success and flat.src_ip is None


def test_windows_log_cleared_is_critical_and_unknown_id():
    ev = parse_windows_event({"EventID": 1102, "Computer": "DC", "SubjectUserName": "Administrator"})
    assert ev.event_type == EventType.log_cleared and classify_event(ev) == Severity.critical
    assert parse_windows_event({"EventID": 9999, "Computer": "DC"}).event_type == EventType.other
    assert parse_windows_event({"nothing": 1}) is None


def test_wazuh_mapping():
    alert = {"id": "1.2", "timestamp": "2026-12-08T10:00:00.000+0000",
             "rule": {"id": "5712", "level": 10, "description": "sshd brute force", "groups": ["authentication_failures"]},
             "agent": {"name": "web1"}, "data": {"srcip": "203.0.113.5", "srcuser": "root"}}
    ev = parse_wazuh_alert(alert)
    assert ev.event_type == EventType.login_failure and ev.severity == Severity.high
    assert ev.external_id == "wazuh:1.2" and ev.host == "web1" and ev.src_ip == "203.0.113.5"
    assert parse_wazuh_alert({"no": "rule"}) is None


def test_wazuh_levels():
    assert [wazuh_level_to_severity(x) for x in (2, 5, 9, 13)] == [Severity.low, Severity.medium,
                                                                 Severity.high, Severity.critical]


def test_helpers():
    assert clean_ip("::ffff:10.0.0.1") == "10.0.0.1"
    assert clean_ip("not-an-ip") is None and clean_ip("-") is None
    assert parse_datetime("2026-12-08T10:00:00").tzinfo is not None
