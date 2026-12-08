"""Telegram alert notifications.

* The bot token comes only from the environment (TELEGRAM_BOT_TOKEN) and is never logged.
* Alert fields can contain attacker-controlled text (usernames, hostnames), so everything is
  HTML-escaped before it goes into a Telegram HTML message.
* Sending happens in a background thread with a timeout: a Telegram outage can never slow down
  or break log ingestion.
* One message per ingest batch (max 5 alerts listed) to avoid flooding the chat.
"""
import html
import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import Alert
from app.models.enums import Severity
from app.models.notification import NotificationSettings

log = logging.getLogger("qorgan.notify")
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="notify")
MAX_LISTED = 5
SEV_ICON = {Severity.critical: "🔴", Severity.high: "🟠", Severity.medium: "🟡", Severity.low: "🔵"}


class TelegramError(Exception):
    pass


def telegram_api(method: str, payload: dict[str, Any] | None = None) -> Any:
    """Calls the Telegram Bot API. Raises TelegramError with a message that never contains the token."""
    token = get_settings().telegram_bot_token
    if not token:
        raise TelegramError("TELEGRAM_BOT_TOKEN is not configured on the server")
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", method="POST",
                                 data=json.dumps(payload or {}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            desc = json.loads(e.read()).get("description", "")
        except ValueError:
            desc = ""
        raise TelegramError(f"Telegram API error {e.code}: {desc}"[:300]) from None
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise TelegramError(f"Telegram unreachable: {type(e).__name__}") from None
    if not body.get("ok"):
        raise TelegramError(f"Telegram API error: {body.get('description', '')}"[:300])
    return body.get("result")


# Replaced in tests.
send_message: Callable[[str, str], None] = lambda chat_id, text: telegram_api(  # noqa: E731
    "sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True})


def get_settings_row(db: Session) -> NotificationSettings:
    row = db.get(NotificationSettings, 1)
    if row is None:
        row = NotificationSettings(id=1, telegram_enabled=False, min_severity=Severity.high)
        db.add(row)
        db.commit()
    return row


def format_alerts(alerts: list[Alert], escalated_ids: set[int] = frozenset()) -> str:
    e = html.escape
    base = get_settings().public_url.rstrip("/")
    worst = Severity.max(*(a.severity for a in alerts))
    lines = [f"{SEV_ICON[worst]} <b>QORǴAN SOC · {len(alerts)} new alert{'s' if len(alerts) > 1 else ''}</b>"]
    for a in sorted(alerts, key=lambda x: -x.severity.rank)[:MAX_LISTED]:
        tag = " ⬆ escalated" if a.id in escalated_ids else ""
        lines.append("")
        lines.append(f"{SEV_ICON[a.severity]} <b>{e(a.severity.value.upper())}</b>{tag} — {e(a.title)}")
        details = [f"Rule: {e(a.rule)}" + (f" ({e(a.mitre_technique)})" if a.mitre_technique else "")]
        if a.host:
            details.append(f"Host: {e(a.host)}")
        if a.username:
            details.append(f"User: {e(a.username)}")
        if a.src_ip:
            details.append(f"IP: <code>{e(str(a.src_ip))}</code>")
        details.append(f"Events: {a.event_count}")
        lines.append(" · ".join(details))
        if base:
            lines.append(f'<a href="{e(base)}/alerts/{a.id}">Open alert #{a.id}</a>')
    if len(alerts) > MAX_LISTED:
        lines.append(f"\n…and {len(alerts) - MAX_LISTED} more")
    return "\n".join(lines)[:4000]  # Telegram limit is 4096


def notify_alerts(db: Session, created: list[Alert], escalated: list[Alert]) -> bool:
    """Queue one Telegram message for alerts at/above the configured severity. Returns True if queued."""
    if not get_settings().telegram_bot_token:
        return False
    cfg = get_settings_row(db)
    if not cfg.telegram_enabled or not cfg.telegram_chat_id:
        return False
    selected = [a for a in [*created, *escalated] if a.severity.rank >= cfg.min_severity.rank]
    if not selected:
        return False
    text = format_alerts(selected, {a.id for a in escalated})
    chat_id = cfg.telegram_chat_id

    def job() -> None:
        try:
            send_message(chat_id, text)
        except Exception as exc:  # never let notification problems escape the worker
            log.warning("telegram notification failed: %s", exc)

    _pool.submit(job)
    return True
