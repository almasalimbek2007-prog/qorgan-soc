from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_ingest_auth
from app.db.session import get_db
from app.schemas.event import MAX_BATCH, EventIn, IngestResult, LinuxLogBatch, WindowsEventBatch
from app.services import ingest_service

router = APIRouter(prefix="/ingest", tags=["ingest"], dependencies=[Depends(require_ingest_auth)])


@router.post("/events", response_model=IngestResult)
def ingest_events(items: list[EventIn] = Body(..., max_length=MAX_BATCH), db: Session = Depends(get_db)):
    """Generic pre-normalized events."""
    return ingest_service.ingest_generic(db, items)


@router.post("/linux", response_model=IngestResult)
def ingest_linux(batch: LinuxLogBatch, db: Session = Depends(get_db)):
    """Raw Linux auth.log / secure lines."""
    return ingest_service.ingest_linux(db, batch.host, batch.lines)


@router.post("/windows", response_model=IngestResult)
def ingest_windows(batch: WindowsEventBatch, db: Session = Depends(get_db)):
    """Windows Security events as JSON (Get-WinEvent / Winlogbeat style)."""
    return ingest_service.ingest_windows(db, batch.events)


@router.post("/wazuh", response_model=IngestResult)
def ingest_wazuh(payload: dict[str, Any] | list[dict[str, Any]] = Body(...), db: Session = Depends(get_db)):
    """Wazuh alerts (custom integration posts one alert; bulk import posts a list)."""
    alerts = payload if isinstance(payload, list) else [payload]
    if not 1 <= len(alerts) <= MAX_BATCH:
        raise HTTPException(422, f"between 1 and {MAX_BATCH} alerts per request")
    return ingest_service.ingest_wazuh(db, alerts)
