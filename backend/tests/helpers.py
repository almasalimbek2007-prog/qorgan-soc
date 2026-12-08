from datetime import datetime, timedelta, timezone

T0 = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)  # 11:00 Asia/Almaty (business hours)


def ev(event_type: str, minutes: float = 0, ip: str | None = "203.0.113.50", user: str = "root",
       host: str = "srv1", **kw) -> dict:
    d = {"timestamp": (T0 + timedelta(minutes=minutes)).isoformat(), "host": host, "os_type": "linux",
         "source": "test", "event_type": event_type, "username": user, "message": f"{event_type} test"}
    if ip:
        d["src_ip"] = ip
    d.update(kw)
    return d


def failures(n: int, ip: str = "203.0.113.50", user: str = "root", start: float = 0, step: float = 0.1,
             **kw) -> list[dict]:
    return [ev("login_failure", start + i * step, ip, user, **kw) for i in range(n)]
