"""Linux auth log (sshd, sudo, useradd, su, PAM) normalization.

Supports classic syslog lines ("Dec  8 19:44:01 host sshd[123]: ...") and RFC3339
lines ("2026-12-08T19:44:01.123+05:00 host sshd[123]: ..."). Lines without a timestamp
(e.g. `sshd -E file` output) are accepted and stamped with receive time.
"""
import hashlib
import re
from datetime import datetime, timezone

from app.models.enums import EventType, OsType
from app.parsers.common import NormalizedEvent, clean_ip, parse_datetime

SYSLOG_RE = re.compile(
    r"^(?P<ts>[A-Z][a-z]{2}\s+\d{1,2}\s\d{2}:\d{2}:\d{2})\s+(?P<host>\S+)\s+(?P<prog>[\w\-./]+)(?:\[\d+\])?:\s*(?P<msg>.*)$"
)
ISO_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+(?P<host>\S+)\s+"
    r"(?P<prog>[\w\-./]+)(?:\[\d+\])?:\s*(?P<msg>.*)$"
)
BARE_RE = re.compile(r"^(?P<prog>[\w\-./]+)(?:\[\d+\])?:\s*(?P<msg>.*)$")

IP = r"(?P<ip>[0-9a-fA-F:.]+)"
PATTERNS: list[tuple[re.Pattern[str], EventType, str]] = [
    (re.compile(rf"Failed (?:password|publickey) for invalid user (?P<user>\S+) from {IP}"),
     EventType.login_failure, "SSH failed login (invalid user)"),
    (re.compile(rf"Failed (?:password|publickey|keyboard-interactive/pam) for (?P<user>\S+) from {IP}"),
     EventType.login_failure, "SSH failed login"),
    (re.compile(rf"Invalid user (?P<user>\S+) from {IP}"), EventType.login_failure, "SSH invalid user"),
    (re.compile(rf"Accepted (?:password|publickey|keyboard-interactive/pam) for (?P<user>\S+) from {IP}"),
     EventType.login_success, "SSH successful login"),
    (re.compile(r"authentication failure;.*rhost=(?P<ip>[0-9a-fA-F:.]+)?(?:\s+user=(?P<user>\S+))?"),
     EventType.login_failure, "PAM authentication failure"),
    (re.compile(r"(?P<user>\S+) : .*COMMAND=(?P<cmd>.*)$"), EventType.sudo_command, "sudo command executed"),
    (re.compile(r"(?P<user>\S+) : (?:\d+ incorrect password attempts?|user NOT in sudoers)"),
     EventType.login_failure, "sudo authentication failure"),
    (re.compile(r"new user: name=(?P<user>[^,\s]+)"), EventType.account_created, "Local user account created"),
    (re.compile(r"delete user '(?P<user>[^']+)'"), EventType.account_deleted, "Local user account deleted"),
    (re.compile(r"add '(?P<user>[^']+)' to (?:shadow )?group '(?:sudo|wheel|admin|root)'"),
     EventType.group_membership_change, "User added to privileged group"),
    (re.compile(r"FAILED su for (?P<user>\S+)"), EventType.login_failure, "su authentication failure"),
    (re.compile(r"Disconnected from (?:authenticating |invalid )?user (?P<user>\S+) " + IP),
     EventType.logout, "SSH session disconnected"),
]

# Ignore noisy lines that duplicate the meaningful ones above
IGNORE = ("pam_unix(sshd:session)", "Connection closed by", "Received disconnect", "PAM 1 more authentication")


def parse_linux_line(line: str, default_host: str, now: datetime | None = None) -> NormalizedEvent | None:
    line = line.strip()
    if not line or any(s in line for s in IGNORE):
        return None
    now = now or datetime.now(timezone.utc)
    host, ts, prog, msg, has_ts = default_host, now, "", line, False

    if m := ISO_RE.match(line):
        ts, host, prog, msg, has_ts = parse_datetime(m["ts"]) or now, m["host"], m["prog"], m["msg"], True
    elif m := SYSLOG_RE.match(line):
        host, prog, msg, has_ts = m["host"], m["prog"], m["msg"], True
        try:  # syslog has no year: use current year, roll back if that is in the future
            ts = datetime.strptime(f"{now.year} {m['ts']}", "%Y %b %d %H:%M:%S").replace(tzinfo=timezone.utc)
            if ts > now.replace(microsecond=0) and (ts - now).days > 1:
                ts = ts.replace(year=now.year - 1)
        except ValueError:
            ts = now
    elif m := BARE_RE.match(line):
        prog, msg = m["prog"], m["msg"]

    for pattern, etype, desc in PATTERNS:
        if etype == EventType.sudo_command and "sudo" not in prog and "sudo" not in line:
            continue
        mm = pattern.search(msg)
        if not mm:
            continue
        gd = mm.groupdict()
        user = gd.get("user")
        message = f"{desc}: {msg}"[:4000]
        return NormalizedEvent(
            timestamp=ts,
            host=host[:255],
            os_type=OsType.linux,
            source=f"linux-{prog.split('/')[-1] or 'auth'}"[:64],
            event_type=etype,
            message=message,
            username=user[:128] if user else None,
            src_ip=clean_ip(gd.get("ip")),
            # Lines with their own timestamp are idempotent: re-sending the same file won't duplicate.
            external_id=("lnx:" + hashlib.sha256(f"{host}|{line}".encode()).hexdigest()[:40]) if has_ts else None,
            raw={"line": line[:4096]},
        )
    return None
