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


SEV_KK = {Severity.critical: "ӨТЕ ҚАУІПТІ", Severity.high: "ҚАУІПТІ", Severity.medium: "ОРТАША", Severity.low: "ТӨМЕН"}

# Plain-Kazakh alert titles (same wording as the web UI) and a one-line "what to do".
RULE_KK: dict[str, tuple[str, str]] = {
    "BRUTE_FORCE": ("{ip} мекенжайынан құпиясөзді жаппай теру",
                    "IP-ді бұғаттаңыз, құпиясөздерді күшейтіңіз."),
    "BRUTE_FORCE_SUCCESS": ("{ip} құпиясөзді теріп, жүйеге кіріп кетті",
                            "Құпиясөзді дереу ауыстырыңыз, IP-ді бұғаттаңыз, серверді тексеріңіз."),
    "PASSWORD_SPRAY": ("{ip} көп аккаунтқа кіріп көрді", "IP-ді бұғаттаңыз, барлық құпиясөздерді тексеріңіз."),
    "ACCOUNT_TARGETED": ("«{user}» аккаунтына әр жерден шабуыл ({host})", "Аккаунт құпиясөзін ауыстырып, MFA қосыңыз."),
    "OFF_HOURS_LOGIN": ("«{user}» түнгі уақытта кірді", "Аккаунт иесінен растаңыз."),
    "NEW_SOURCE_LOGIN": ("«{user}» жаңа сыртқы IP-ден кірді: {ip}", "Өзіңіз болмасаңыз, құпиясөзді ауыстырыңыз."),
    "WATCHLIST_IP": ("Қара тізімдегі {ip} мекенжайынан кіру", "IP шынымен бұғатталғанын тексеріңіз."),
    "LOG_CLEARED": ("{host}: қауіпсіздік журналы өшірілді", "Компьютерді бұзылған деп санап, тексеріңіз."),
    "PRIV_GROUP_CHANGE": ("{host}: пайдаланушы әкімшілер тобына қосылды", "Бұл өзгерісті кім жасағанын тексеріңіз."),
    "ACCOUNT_CREATED": ("{host}: жаңа аккаунт ашылды", "Аккаунт рұқсатпен ашылғанын тексеріңіз."),
    "SERVICE_INSTALLED": ("{host}: жаңа қызмет орнатылды", "Қызметті кім орнатқанын тексеріңіз."),
}


def kk_title(a: Alert) -> tuple[str, str]:
    """(title, advice) in Kazakh; falls back to the English title for unknown rules."""
    if a.rule not in RULE_KK:
        return a.title, ""
    title, todo = RULE_KK[a.rule]
    return title.format(ip=a.src_ip or "?", user=a.username or "?", host=a.host or "?"), todo


TEXT = {
    "kk": {"head": "{n} жаңа ескерту", "up": " ⬆ күшейді", "host": "Компьютер", "user": "Аккаунт",
           "events": "Оқиға саны", "open": "Ескертуді ашу", "more": "…және тағы {n} ескерту"},
    "en": {"head": "{n} new alert(s)", "up": " ⬆ escalated", "host": "Host", "user": "User",
           "events": "Events", "open": "Open alert", "more": "…and {n} more"},
}
TEST_MESSAGE = {
    "kk": "✅ <b>QORǴAN SOC</b>: Telegram ескертулері жұмыс істейді.\nҚауіп табылғанда хабарлама осы чатқа келеді.",
    "en": "✅ <b>QORǴAN SOC</b>: Telegram notifications are working.\nAlerts will arrive in this chat.",
}


def format_alerts(alerts: list[Alert], escalated_ids: set[int] = frozenset(), lang: str = "kk") -> str:
    """One Telegram message (HTML) in Kazakh or English. Every value is escaped: attackers control usernames/hosts."""
    lang = lang if lang in TEXT else "kk"
    tx, e = TEXT[lang], html.escape
    base = get_settings().public_url.rstrip("/")
    worst = Severity.max(*(a.severity for a in alerts))
    lines = [f"{SEV_ICON[worst]} <b>QORǴAN SOC · {tx['head'].format(n=len(alerts))}</b>"]
    for a in sorted(alerts, key=lambda x: -x.severity.rank)[:MAX_LISTED]:
        title, todo = kk_title(a) if lang == "kk" else (a.title, "")
        sev = SEV_KK[a.severity] if lang == "kk" else a.severity.value.upper()
        tag = tx["up"] if a.id in escalated_ids else ""
        lines.append("")
        lines.append(f"{SEV_ICON[a.severity]} <b>{sev}</b>{tag} — {e(title)}")
        details = []
        if a.host:
            details.append(f"{tx['host']}: {e(a.host)}")
        if a.username:
            details.append(f"{tx['user']}: {e(a.username)}")
        if a.src_ip:
            details.append(f"IP: <code>{e(str(a.src_ip))}</code>")
        details.append(f"{tx['events']}: {a.event_count}")
        lines.append(" · ".join(details))
        if todo:
            lines.append(f"👉 {e(todo)}")
        lines.append(f"<i>{e(a.rule)}" + (f" · MITRE {e(a.mitre_technique)}" if a.mitre_technique else "") + "</i>")
        if base:
            lines.append(f'<a href="{e(base)}/alerts/{a.id}">{tx["open"]} #{a.id}</a>')
    if len(alerts) > MAX_LISTED:
        lines.append("\n" + tx["more"].format(n=len(alerts) - MAX_LISTED))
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
    text = format_alerts(selected, {a.id for a in escalated}, cfg.language)
    chat_id = cfg.telegram_chat_id

    def job() -> None:
        try:
            send_message(chat_id, text)
        except Exception as exc:  # never let notification problems escape the worker
            log.warning("telegram notification failed: %s", exc)

    _pool.submit(job)
    return True
