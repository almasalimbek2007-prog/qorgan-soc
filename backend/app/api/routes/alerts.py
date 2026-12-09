from datetime import datetime
from ipaddress import IPv4Network, IPv6Network
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_analyst, require_viewer
from app.db.session import get_db
from app.models.alert import Alert
from app.models.enums import AlertStatus, Severity
from app.models.user import User
from app.schemas.alert import AlertBulkUpdate, AlertDetail, AlertOut, AlertUpdate
from app.schemas.common import Page
from app.services import case_service
from app.services.search_service import AlertFilter, search_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=Page[AlertOut], dependencies=[Depends(require_viewer)])
def list_alerts(
    q: Annotated[str | None, Query(max_length=200)] = None,
    status: Annotated[list[AlertStatus] | None, Query()] = None,
    severity: Annotated[list[Severity] | None, Query()] = None,
    rule: Annotated[str | None, Query(max_length=64, pattern=r"^[A-Z_]+$")] = None,
    src_ip: IPv4Network | IPv6Network | None = None,
    host: Annotated[str | None, Query(max_length=255)] = None,
    assignee_id: Annotated[int | None, Query(ge=1)] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    f = AlertFilter(q, status, severity, rule, src_ip, host, assignee_id, date_from, date_to)
    items, total = search_alerts(db, f, limit, offset)
    return Page(items=[AlertOut.model_validate(a) for a in items], total=total, limit=limit, offset=offset)


@router.get("/{alert_id}", response_model=AlertDetail, dependencies=[Depends(require_viewer)])
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    return alert


@router.post("/bulk-status")
def bulk_status(body: AlertBulkUpdate, db: Session = Depends(get_db), user: User = Depends(require_analyst)):
    try:
        return {"updated": case_service.bulk_update_status(db, body.ids, body.status, user)}
    except case_service.CaseError as e:
        raise HTTPException(422, str(e)) from None


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(alert_id: int, body: AlertUpdate, db: Session = Depends(get_db),
                 user: User = Depends(require_analyst)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    try:
        return case_service.update_alert(db, alert, body, user)
    except case_service.CaseError as e:
        raise HTTPException(422, str(e)) from None
