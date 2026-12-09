"""Built-in attack demonstration (for training and project defence).

Nothing is attacked: the scenarios only *generate log lines / Windows events* that look like an
attack and feed them through the normal ingest pipeline (parsers -> storage -> detection -> alerts
-> Telegram). Source IPs come from the documentation ranges TEST-NET-2/3 (RFC 5737), which are never
routed on the internet, and hosts are named demo-*, so demo data is easy to recognise.
"""
import random
from datetime import datetime, timedelta, timezone
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.services import ingest_service

DEMO_NETS = ("198.51.100", "203.0.113")
LINUX_HOST = "demo-linux-01"
WIN_HOST = "DEMO-WIN-01"


class Scenario(str, Enum):
    ssh_bruteforce = "ssh_bruteforce"
    rdp_bruteforce = "rdp_bruteforce"
    password_spray = "password_spray"


def random_demo_ip() -> str:
    return f"{random.choice(DEMO_NETS)}.{random.randint(10, 250)}"


def _syslog(ts: datetime, pid: int, msg: str) -> str:
    # Classic syslog timestamps carry no zone; the Linux parser reads them as UTC.
    return f"{ts.astimezone(timezone.utc):%b %e %H:%M:%S} {LINUX_HOST} sshd[{pid}]: {msg}"


def _win(ts: datetime, eid: int, record: int, **data) -> dict:
    return {"System": {"EventID": eid, "Computer": WIN_HOST, "EventRecordID": record, "Channel": "Security",
                       "TimeCreated": {"SystemTime": ts.isoformat()}},
            "EventData": data}


def run(db: Session, scenario: Scenario, ip: str | None = None, now: datetime | None = None) -> dict:
    ip = ip or random_demo_ip()
    now = now or datetime.now(timezone.utc)
    start = now - timedelta(seconds=150)
    port = random.randint(40000, 60000)

    if scenario is Scenario.ssh_bruteforce:
        lines = [_syslog(start + timedelta(seconds=10 * i), 4100 + i,
                         f"Failed password for root from {ip} port {port + i} ssh2") for i in range(12)]
        lines.append(_syslog(start + timedelta(seconds=130), 4200, f"Accepted password for root from {ip} port {port + 20} ssh2"))
        result = ingest_service.ingest_linux(db, LINUX_HOST, lines)
    elif scenario is Scenario.password_spray:
        users = ["alice", "bob", "dana", "erlan", "aigerim", "marat", "zhanna"]
        lines = [_syslog(start + timedelta(seconds=15 * i), 4300 + i,
                         f"Failed password for invalid user {u} from {ip} port {port + i} ssh2") for i, u in enumerate(users)]
        result = ingest_service.ingest_linux(db, LINUX_HOST, lines)
    else:  # RDP brute force against a Windows host, then a successful logon
        rec = random.randint(10_000_000, 90_000_000)
        events = [_win(start + timedelta(seconds=8 * i), 4625, rec + i, TargetUserName="Administrator",
                       IpAddress=ip, LogonType=10, WorkstationName="KALI") for i in range(12)]
        events.append(_win(start + timedelta(seconds=120), 4624, rec + 20, TargetUserName="Administrator",
                           IpAddress=ip, LogonType=10, WorkstationName="KALI"))
        result = ingest_service.ingest_windows(db, events)

    alerts = db.scalars(select(Alert).where(Alert.src_ip == ip).order_by(Alert.id)).all()
    return {"scenario": scenario.value, "src_ip": ip, "result": result.model_dump(),
            "alerts": [{"id": a.id, "rule": a.rule, "title": a.title, "severity": a.severity.value,
                        "username": a.username, "host": a.host} for a in alerts]}
