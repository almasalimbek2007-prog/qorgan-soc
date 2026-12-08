"""Generates deterministic demo logs for QORǴAN SOC.

All IPs are from RFC 5737 documentation ranges (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24)
or private lab ranges — no real systems are referenced.

Scenario (times in UTC, Asia/Almaty = UTC+5) on 2026-12-01:
  06:00-12:00  normal work: SSH and Windows logons from the office network 10.10.20.0/24
  09:10        SSH brute-force from 203.0.113.45 against srv-web-01 (40 failures in ~3 min)
  09:14        ... followed by a SUCCESSFUL login as 'deploy' from the same IP  -> critical
  09:16        attacker uses sudo, creates user 'support' and adds it to sudo group
  10:00        password spraying from 198.51.100.23 against 8 accounts
  11:30        RDP brute-force from 192.0.2.77 against DC-01 'Administrator' (15 failures)
  11:40        new account 'svc_backup' created, added to Administrators, audit log cleared
  20:30        off-hours (01:30 local) login by 'aliya' from a new IP 192.0.2.10
Run:  python sample-data/generate_samples.py
"""
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).parent
BASE = datetime(2026, 12, 1, tzinfo=timezone.utc)
rnd = random.Random(42)


def syslog(ts: datetime, host: str, prog: str, msg: str) -> str:
    return f"{ts:%b} {ts.day:2d} {ts:%H:%M:%S} {host} {prog}[{rnd.randint(1000, 9999)}]: {msg}"


def linux() -> list[str]:
    L: list[tuple[datetime, str]] = []
    h = "srv-web-01"
    for i, user in enumerate(["aliya", "nurlan", "deploy", "aliya", "dana"]):
        ts = BASE + timedelta(hours=6, minutes=17 * i)
        L.append((ts, syslog(ts, h, "sshd", f"Accepted publickey for {user} from 10.10.20.{15 + i} port {50000 + i} ssh2")))
    L.append((BASE + timedelta(hours=6, minutes=1), syslog(BASE + timedelta(hours=6, minutes=1), h, "sshd",
              "Accepted publickey for deploy from 10.10.20.30 port 51515 ssh2")))
    t = BASE + timedelta(hours=9, minutes=10)
    users = ["root", "admin", "ubuntu", "test", "oracle", "deploy"]
    for i in range(40):
        t += timedelta(seconds=rnd.randint(2, 6))
        u = users[i % len(users)]
        msg = (f"Failed password for {u} from 203.0.113.45 port {40000 + i} ssh2" if u in ("root", "deploy")
               else f"Failed password for invalid user {u} from 203.0.113.45 port {40000 + i} ssh2")
        L.append((t, syslog(t, h, "sshd", msg)))
    t += timedelta(seconds=20)
    L.append((t, syslog(t, h, "sshd", "Accepted password for deploy from 203.0.113.45 port 41999 ssh2")))
    t += timedelta(minutes=2)
    L.append((t, syslog(t, h, "sudo", "deploy : TTY=pts/1 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/sbin/useradd -m support")))
    L.append((t, syslog(t, h, "useradd", "new user: name=support, UID=1005, GID=1005, home=/home/support, shell=/bin/bash")))
    t += timedelta(seconds=30)
    L.append((t, syslog(t, h, "usermod", "add 'support' to group 'sudo'")))
    L.append((t, syslog(t, h, "sudo", "deploy : TTY=pts/1 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow")))

    t = BASE + timedelta(hours=10)
    for i, u in enumerate(["aliya", "nurlan", "dana", "deploy", "backup", "ivan", "admin", "postgres"] * 2):
        t += timedelta(seconds=rnd.randint(10, 30))
        L.append((t, syslog(t, "srv-db-01", "sshd", f"Failed password for {u} from 198.51.100.23 port {42000 + i} ssh2")))

    t = BASE + timedelta(hours=20, minutes=30)
    L.append((t, syslog(t, h, "sshd", "Accepted password for aliya from 192.0.2.10 port 52222 ssh2")))
    for i in range(3):
        t = BASE + timedelta(hours=7, minutes=5 * i)
        L.append((t, syslog(t, h, "sshd", f"Failed password for nurlan from 10.10.20.16 port {53000 + i} ssh2")))
    L.sort(key=lambda x: x[0])
    return [line for _, line in L]


def win(ts: datetime, eid: int, computer: str, record: int, **data) -> dict:
    return {"System": {"EventID": eid, "Computer": computer, "EventRecordID": record,
                       "TimeCreated": {"SystemTime": ts.isoformat()}, "Channel": "Security"},
            "EventData": data}


def windows() -> list[dict]:
    ev: list[dict] = []
    rec = 100000
    for i, (u, ip) in enumerate([("aliya", "10.10.20.15"), ("nurlan", "10.10.20.16"), ("dana", "10.10.20.19")]):
        rec += 1
        ev.append(win(BASE + timedelta(hours=6, minutes=30 + i * 7), 4624, "WS-07.corp.lab", rec,
                      TargetUserName=u, TargetDomainName="CORP", IpAddress=ip, LogonType=3,
                      WorkstationName=f"PC-{i}"))
    t = BASE + timedelta(hours=11, minutes=30)
    for i in range(15):
        rec += 1
        t += timedelta(seconds=rnd.randint(3, 9))
        ev.append(win(t, 4625, "DC-01.corp.lab", rec, TargetUserName="Administrator", TargetDomainName="CORP",
                      IpAddress="192.0.2.77", LogonType=10, Status="0xC000006D", SubStatus="0xC000006A",
                      WorkstationName="KALI"))
    t = BASE + timedelta(hours=11, minutes=40)
    rec += 1
    ev.append(win(t, 4720, "DC-01.corp.lab", rec, TargetUserName="svc_backup", SubjectUserName="Administrator"))
    rec += 1
    ev.append(win(t + timedelta(seconds=20), 4732, "DC-01.corp.lab", rec, TargetUserName="Administrators",
                  MemberName="CN=svc_backup,CN=Users,DC=corp,DC=lab", SubjectUserName="Administrator"))
    rec += 1
    ev.append(win(t + timedelta(minutes=1), 4688, "DC-01.corp.lab", rec, SubjectUserName="Administrator",
                  NewProcessName="C:\\Windows\\System32\\wevtutil.exe", CommandLine="wevtutil cl Security"))
    rec += 1
    ev.append(win(t + timedelta(minutes=1, seconds=5), 1102, "DC-01.corp.lab", rec, SubjectUserName="Administrator"))
    return ev


def wazuh() -> list[dict]:
    def a(i: int, ts: datetime, rule_id: int, level: int, desc: str, groups: list[str], agent: str, data: dict):
        return {"id": f"1764{i:06d}.{i}", "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S.000+0000"),
                "rule": {"id": str(rule_id), "level": level, "description": desc, "groups": groups},
                "agent": {"id": f"00{i % 3 + 1}", "name": agent}, "manager": {"name": "wazuh-manager"},
                "data": data, "full_log": desc}

    t = BASE + timedelta(hours=9, minutes=12)
    return [
        a(1, t, 5712, 10, "sshd: brute force trying to get access to the system. Authentication failed.",
          ["syslog", "sshd", "authentication_failures"], "srv-web-01", {"srcip": "203.0.113.45", "srcuser": "root"}),
        a(2, t + timedelta(minutes=3), 5715, 3, "sshd: authentication success.",
          ["syslog", "sshd", "authentication_success"], "srv-web-01", {"srcip": "203.0.113.45", "dstuser": "deploy"}),
        a(3, BASE + timedelta(hours=9, minutes=30), 550, 7, "Integrity checksum changed: /etc/passwd",
          ["ossec", "syscheck"], "srv-web-01", {}),
        a(4, BASE + timedelta(hours=9, minutes=31), 100100, 12, "Rootkit-like hidden process detected (lab rule)",
          ["rootcheck"], "srv-web-01", {}),
        a(5, BASE + timedelta(hours=11, minutes=31), 60122, 5, "Logon failure - Unknown user or bad password.",
          ["windows", "authentication_failed"], "DC-01",
          {"srcip": "192.0.2.77", "win": {"system": {"eventID": "4625"},
                                          "eventdata": {"targetUserName": "Administrator", "ipAddress": "192.0.2.77"}}}),
    ]


if __name__ == "__main__":
    (OUT / "linux_auth.log").write_text("\n".join(linux()) + "\n")
    (OUT / "windows_security.json").write_text(json.dumps(windows(), indent=1))
    (OUT / "wazuh_alerts.json").write_text(json.dumps(wazuh(), indent=1))
    print("written:", *(p.name for p in OUT.glob("*.*") if p.suffix in (".log", ".json")))
