from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.config import get_settings
from app.db.session import get_db
from app.models.enums import Severity
from app.models.user import User
from app.services import notify
from app.services.audit_service import audit

router = APIRouter(prefix="/notifications/telegram", tags=["notifications"])


class TelegramSettingsOut(BaseModel):
    token_configured: bool
    enabled: bool
    chat_id: str | None
    min_severity: Severity
    public_url: str


class TelegramSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    chat_id: str | None = Field(default=None, pattern=r"^-?\d{1,20}$|^@[A-Za-z0-9_]{5,32}$")
    min_severity: Severity = Severity.high


class ChatOut(BaseModel):
    chat_id: str
    title: str
    type: str


def _out(db: Session) -> TelegramSettingsOut:
    row = notify.get_settings_row(db)
    s = get_settings()
    return TelegramSettingsOut(token_configured=bool(s.telegram_bot_token), enabled=row.telegram_enabled,
                               chat_id=row.telegram_chat_id, min_severity=row.min_severity, public_url=s.public_url)


@router.get("", response_model=TelegramSettingsOut, dependencies=[Depends(require_admin)])
def get_telegram(db: Session = Depends(get_db)):
    return _out(db)


@router.put("", response_model=TelegramSettingsOut)
def put_telegram(body: TelegramSettingsIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    if body.enabled and not body.chat_id:
        raise HTTPException(422, "chat_id is required to enable notifications")
    row = notify.get_settings_row(db)
    row.telegram_enabled, row.telegram_chat_id, row.min_severity = body.enabled, body.chat_id, body.min_severity
    audit(db, admin, "notifications.telegram.update", details=body.model_dump(mode="json"))
    db.commit()
    return _out(db)


@router.get("/chats", response_model=list[ChatOut], dependencies=[Depends(require_admin)])
def discover_chats():
    """Chats that recently wrote to the bot (send /start to the bot first)."""
    try:
        updates = notify.telegram_api("getUpdates", {"limit": 100, "allowed_updates": ["message", "my_chat_member"]})
    except notify.TelegramError as e:
        raise HTTPException(502, str(e)) from None
    chats: dict[str, ChatOut] = {}
    for u in updates or []:
        msg = u.get("message") or u.get("my_chat_member") or {}
        chat = msg.get("chat") or {}
        if "id" in chat:
            title = chat.get("title") or " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")])) \
                or chat.get("username") or "?"
            chats[str(chat["id"])] = ChatOut(chat_id=str(chat["id"]), title=title[:100], type=chat.get("type", "?"))
    return list(chats.values())


@router.post("/test")
def send_test(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = notify.get_settings_row(db)
    if not row.telegram_chat_id:
        raise HTTPException(422, "Set a chat_id first")
    try:
        notify.send_message(row.telegram_chat_id, "✅ <b>QORǴAN SOC</b>: Telegram ескертулері жұмыс істейді.\n"
                            "Test notification — alerts will arrive here.")
    except notify.TelegramError as e:
        raise HTTPException(502, str(e)) from None
    audit(db, admin, "notifications.telegram.test")
    db.commit()
    return {"sent": True}
