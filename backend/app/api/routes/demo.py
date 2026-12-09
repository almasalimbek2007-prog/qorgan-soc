from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.services import demo_attack
from app.services.audit_service import audit

router = APIRouter(prefix="/demo", tags=["demo"])


class DemoAttackIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: demo_attack.Scenario = demo_attack.Scenario.ssh_bruteforce


@router.post("/attack")
def demo_attack_run(body: DemoAttackIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Simulates an attack by generating log events only (no network traffic, documentation IPs)."""
    out = demo_attack.run(db, body.scenario)
    audit(db, admin, "demo.attack", target=out["src_ip"], details={"scenario": out["scenario"]})
    db.commit()
    return out
