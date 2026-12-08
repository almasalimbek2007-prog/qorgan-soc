"""Load the demo dataset from sample-data/ (shifted by whole days so it looks recent)."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.watchlist import WatchlistEntry
from app.parsers.common import NormalizedEvent
from app.parsers.linux import parse_linux_line
from app.parsers.wazuh import parse_wazuh_alert
from app.parsers.windows import parse_windows_event
from app.schemas.event import IngestResult
from app.services.ingest_service import store_events

DEFAULT_DIR = Path(os.environ.get("SAMPLE_DATA_DIR", Path(__file__).resolve().parents[3] / "sample-data"))

DEMO_WATCHLIST = [("203.0.113.0/24", "Known scanner range (demo threat intel)")]


def load_sample_events(sample_dir: Path = DEFAULT_DIR) -> list[NormalizedEvent]:
    events: list[NormalizedEvent] = []
    for line in (sample_dir / "linux_auth.log").read_text().splitlines():
        if ev := parse_linux_line(line, "unknown-linux"):
            events.append(ev)
    for raw in json.loads((sample_dir / "windows_security.json").read_text()):
        if ev := parse_windows_event(raw):
            events.append(ev)
    for raw in json.loads((sample_dir / "wazuh_alerts.json").read_text()):
        if ev := parse_wazuh_alert(raw):
            events.append(ev)
    return events


def shift_to_recent(events: list[NormalizedEvent], now: datetime | None = None) -> None:
    """Move all events by an integer number of days so the newest is within the last 24h.
    Whole days keep the hour-of-day intact (important for the off-hours rule)."""
    now = now or datetime.now(timezone.utc)
    newest = max(e.timestamp for e in events)
    days = (now - newest) // timedelta(days=1)
    for e in events:
        e.timestamp += timedelta(days=days)


def seed_demo(db: Session, sample_dir: Path = DEFAULT_DIR, now: datetime | None = None) -> IngestResult:
    for net, reason in DEMO_WATCHLIST:
        if not db.scalar(select(WatchlistEntry).where(WatchlistEntry.network == net)):
            db.add(WatchlistEntry(network=net, reason=reason))
    db.commit()
    events = load_sample_events(sample_dir)
    shift_to_recent(events, now)
    return store_events(db, events, len(events), notify=False)  # demo data: no Telegram flood
