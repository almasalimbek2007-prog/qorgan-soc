from datetime import datetime
from ipaddress import IPv4Network, IPv6Network
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_viewer
from app.db.session import get_db
from app.models.enums import EventType, OsType, Severity
from app.models.event import SecurityEvent
from app.schemas.common import Page
from app.schemas.event import EventDetail, EventOut
from app.services.search_service import EventFilter, search_events

router = APIRouter(prefix="/events", tags=["events"], dependencies=[Depends(require_viewer)])


def event_filter(
    q: Annotated[str | None, Query(max_length=200)] = None,
    host: Annotated[str | None, Query(max_length=255)] = None,
    username: Annotated[str | None, Query(max_length=128)] = None,
    source: Annotated[str | None, Query(max_length=64)] = None,
    src_ip: Annotated[IPv4Network | IPv6Network | None, Query(description="IP or CIDR")] = None,
    os_type: Annotated[list[OsType] | None, Query()] = None,
    event_type: Annotated[list[EventType] | None, Query()] = None,
    severity: Annotated[list[Severity] | None, Query()] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> EventFilter:
    return EventFilter(q, host, username, source, src_ip, os_type, event_type, severity, date_from, date_to)


@router.get("", response_model=Page[EventOut])
def list_events(
    f: EventFilter = Depends(event_filter),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0, le=1_000_000),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    db: Session = Depends(get_db),
):
    items, total = search_events(db, f, limit, offset, order == "desc")
    return Page(items=[EventOut.model_validate(i) for i in items], total=total, limit=limit, offset=offset)


@router.get("/{event_id}", response_model=EventDetail)
def get_event(event_id: int, db: Session = Depends(get_db)):
    ev = db.get(SecurityEvent, event_id)
    if ev is None:
        raise HTTPException(404, "Event not found")
    return ev
