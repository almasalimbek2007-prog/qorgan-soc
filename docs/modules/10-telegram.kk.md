# 10-модуль: Telegram ескертулері

## Не жасалды
Жаңа алерт пайда болғанда (немесе бар алерттің деңгейі көтерілгенде) SOC Telegram-ға хабарлама жібереді.
Бір детекция айналымындағы барлық алерттер **бір хабарламаға** жиналады (спам болмас үшін).
Тек таңдалған деңгейден (әдепкі: High) жоғары алерттер жіберіледі.

## Қалай жұмыс істейді
1. `ingest_service.store_events` оқиғаларды сақтайды → `run_detection` алерттер жасайды.
2. Жаңа және «эскалацияланған» алерттер `notify.notify_alerts` функциясына беріледі.
3. `notify.py` баптауларды (`notification_settings` кестесі, жалғыз жол id=1) тексереді,
   хабарламаны HTML-escape арқылы қауіпсіз құрастырады және фондық ағында (ThreadPool) жібереді —
   Telegram баяу болса да лог қабылдау тоқтамайды.
4. Telegram қатесі ешқашан ingest-ті бұзбайды, ал қате мәтінінде бот токені болмайды.

## Файлдар
- `backend/app/services/notify.py` — Telegram API, форматтау, жіберу
- `backend/app/api/routes/notifications.py` — админ API (баптау, чаттарды табу, тест)
- `backend/app/models/notification.py`, `backend/alembic/versions/0003_notification_settings.py`
- `frontend/src/components/TelegramSettings.tsx` — Admin бетіндегі панель
- `backend/tests/test_notifications.py` — 9 тест

## Қалай іске қосу
1. Telegram-да **@BotFather** → `/newbot` → токен аласыз.
2. Токенді `TELEGRAM_BOT_TOKEN` орта айнымалысына қойыңыз (Render → Environment немесе `.env`). Чатқа/кодқа ЕШҚАШАН жазбаңыз.
3. Ботқа `/start` жазыңыз (немесе ботты топқа қосыңыз).
4. Сайтта: **Admin → Telegram** → «Find chats» → чатты таңдау → Enable → Save → «Send test».

## Не үйренесіз
- Құпияларды (токен) тек ортада сақтау принципі
- Сыртқы API-ді фондық ағында шақыру және қателерге төзімділік
- Хабарламаларды топтау (alert fatigue-ке қарсы)
- HTML injection-нан қорғау (`html.escape`)
