"""Ingestion pipeline: parse -> classify severity -> store (dedup) -> detect."""
import logging
from collections.abc import Iterable
from typing import Any


from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.event import SecurityEvent
from app.parsers.common import NormalizedEvent
from app.parsers.linux import parse_linux_line
from app.parsers.wazuh import parse_wazuh_alert
from app.parsers.windows import parse_windows_event
from app.schemas.event import EventIn, IngestResult
from app.services.detection import run_detection
from app.services.notify import notify_alerts
from app.services.severity import classify_event

log = logging.getLogger("qorgan.ingest")


def store_events(db: Session, events: Iterable[NormalizedEvent], received: int, run_rules: bool = True,
                 notify: bool = True) -> IngestResult:
    events = list(events)
    stored: list[SecurityEvent] = []
    duplicates = 0
    for ne in events:
        values = dict(
            timestamp=ne.timestamp, host=ne.host, os_type=ne.os_type, source=ne.source,
            event_type=ne.event_type, severity=classify_event(ne), username=ne.username,
            src_ip=ne.src_ip, event_code=ne.event_code, wazuh_rule_level=ne.wazuh_rule_level,
            message=ne.message, raw=ne.raw, external_id=ne.external_id,
        )
        if ne.external_id:
            # Idempotent: the same Wazuh alert / log line sent twice is stored once.
            new_id = db.scalar(insert(SecurityEvent).values(**values)
                               .on_conflict_do_nothing(index_elements=["external_id"])
                               .returning(SecurityEvent.id))
            if new_id is None:
                duplicates += 1
                continue
            stored.append(db.get(SecurityEvent, new_id))
        else:
            obj = SecurityEvent(**values)
            db.add(obj)
            db.flush()
            stored.append(obj)

    escalated: list = []
    alerts = run_detection(db, stored, escalated=escalated) if run_rules else []
    db.commit()
    if notify and (alerts or escalated):
        try:
            notify_alerts(db, alerts, escalated)
        except Exception:  # notifications must never break ingestion
            log.exception("notification step failed")
    result = IngestResult(received=received, stored=len(stored), duplicates=duplicates,
                          unparsed=received - len(events), alerts_created=len(alerts))
    log.info("ingest: %s", result.model_dump())
    return result


def ingest_generic(db: Session, items: list[EventIn]) -> IngestResult:
    events = [NormalizedEvent(
        timestamp=i.timestamp, host=i.host, os_type=i.os_type, source=i.source, event_type=i.event_type,
        message=i.message, username=i.username, src_ip=str(i.src_ip) if i.src_ip else None,
        severity=i.severity, event_code=i.event_code, external_id=i.external_id, raw=i.raw,
    ) for i in items]
    return store_events(db, events, len(items))


def ingest_linux(db: Session, host: str, lines: list[str]) -> IngestResult:
    parsed = [e for line in lines if (e := parse_linux_line(line, host))]
    return store_events(db, parsed, len(lines))


def ingest_windows(db: Session, raw_events: list[dict[str, Any]]) -> IngestResult:
    parsed = [e for r in raw_events if (e := parse_windows_event(r))]
    return store_events(db, parsed, len(raw_events))


def ingest_wazuh(db: Session, alerts: list[dict[str, Any]]) -> IngestResult:
    parsed = [e for a in alerts if (e := parse_wazuh_alert(a))]
    return store_events(db, parsed, len(alerts))


