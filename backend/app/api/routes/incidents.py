from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_analyst, require_viewer
from app.db.session import get_db
from app.models.enums import IncidentStatus, Severity
from app.models.incident import Incident
from app.models.user import User
from app.schemas.alert import (IncidentCreate, IncidentDetail, IncidentOut, IncidentUpdate, NoteIn,
                               NoteOut)
from app.schemas.common import Page
from app.services import case_service

router = APIRouter(prefix="/incidents", tags=["incidents"])


def _out(inc: Incident, count: int) -> IncidentOut:
    return IncidentOut.model_validate(inc).model_copy(update={"alert_count": count})


def _get(db: Session, incident_id: int) -> Incident:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(404, "Incident not found")
    return inc


@router.get("", response_model=Page[IncidentOut], dependencies=[Depends(require_viewer)])
def list_incidents(
    status: list[IncidentStatus] | None = Query(None),
    severity: list[Severity] | None = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Incident)
    if status:
        stmt = stmt.where(Incident.status.in_(status))
    if severity:
        stmt = stmt.where(Incident.severity.in_(severity))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(db.scalars(stmt.order_by(Incident.created_at.desc(), Incident.id.desc()).limit(limit).offset(offset)))
    counts = case_service.alert_counts(db, [i.id for i in items])
    return Page(items=[_out(i, counts.get(i.id, 0)) for i in items], total=total, limit=limit, offset=offset)


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(body: IncidentCreate, db: Session = Depends(get_db), user: User = Depends(require_analyst)):
    try:
        inc = case_service.create_incident(db, body, user)
    except case_service.CaseError as e:
        raise HTTPException(422, str(e)) from None
    return _out(inc, len(body.alert_ids))


@router.get("/{incident_id}", response_model=IncidentDetail, dependencies=[Depends(require_viewer)])
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    inc = _get(db, incident_id)
    return IncidentDetail.model_validate(inc).model_copy(update={"alert_count": len(inc.alerts)})


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: int, body: IncidentUpdate, db: Session = Depends(get_db),
                    user: User = Depends(require_analyst)):
    inc = _get(db, incident_id)
    try:
        inc = case_service.update_incident(db, inc, body, user)
    except case_service.CaseError as e:
        raise HTTPException(422, str(e)) from None
    return _out(inc, len(inc.alerts))


@router.post("/{incident_id}/notes", response_model=NoteOut, status_code=201)
def add_note(incident_id: int, body: NoteIn, db: Session = Depends(get_db), user: User = Depends(require_analyst)):
    return case_service.add_note(db, _get(db, incident_id), body.body, user)
