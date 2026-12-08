from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_analyst, require_viewer
from app.db.session import get_db
from app.models.user import User
from app.models.watchlist import WatchlistEntry
from app.schemas.misc import WatchlistIn, WatchlistOut
from app.services.audit_service import audit

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("", response_model=list[WatchlistOut], dependencies=[Depends(require_viewer)])
def list_entries(db: Session = Depends(get_db)):
    return list(db.scalars(select(WatchlistEntry).order_by(WatchlistEntry.id)))


@router.post("", response_model=WatchlistOut, status_code=201)
def add_entry(body: WatchlistIn, db: Session = Depends(get_db), user: User = Depends(require_analyst)):
    entry = WatchlistEntry(network=str(body.network), reason=body.reason, added_by_id=user.id)
    db.add(entry)
    audit(db, user, "watchlist.add", str(body.network), {"reason": body.reason})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Network already on watchlist") from None
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=204)
def delete_entry(entry_id: int, db: Session = Depends(get_db), user: User = Depends(require_analyst)):
    entry = db.get(WatchlistEntry, entry_id)
    if entry is None:
        raise HTTPException(404, "Not found")
    audit(db, user, "watchlist.delete", str(entry.network))
    db.delete(entry)
    db.commit()
