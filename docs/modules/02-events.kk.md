# Модуль 2: Қауіпсіздік оқиғаларын сақтау және қабылдау API

## 1. Не жасалды?
Логтарды бір стандартты пішінге келтіріп (нормализация) PostgreSQL-да сақтайтын жүйе. Қабылдау API-і
(`/api/v1/ingest/*`) және демо-деректер (`sample-data/`) дайындалды.

## 2. Код қалай жұмыс істейді?
- `models/event.py` — `security_events` кестесі: уақыт, хост, ОЖ, көз, оқиға түрі, деңгей, user, IP (`INET` типі),
  бастапқы лог (`raw`, JSONB) және `external_id`.
- `external_id` бірегей (UNIQUE). Бір лог жолын екі рет жіберсе, `INSERT … ON CONFLICT DO NOTHING` екінші
  көшірмені өткізіп жібереді (**идемпотенттік**).
- `schemas/event.py` — Pydantic тексерісі: бір сұрауда ≤1000 жол, жол ≤8192 таңба, `raw` ≤64 КБ, IP дұрыс
  болуы керек, артық өрістерге тыйым (`extra="forbid"`).
- `api/deps.py::require_ingest_auth` — коллекторлар `X-API-Key` header-імен кіреді (кілт `hmac.compare_digest`
  арқылы салыстырылады — timing шабуылынан қорғаныс), ал аналитиктер JWT-мен кіре алады.
- `services/ingest_service.py` — конвейер: **parse → severity → store → detect**.
- `sample-data/generate_samples.py` шабуыл сценарийін генерациялайды (тек RFC 5737 құжаттама IP-лері).
  `python -m app.cli seed-demo` оларды бүгінгі күнге жылжытып жүктейді.

## 3. Файлдар
`backend/app/models/{enums,event}.py`, `schemas/event.py`, `services/ingest_service.py`, `services/seed.py`,
`api/routes/ingest.py`, `api/routes/events.py`, `alembic/versions/0002_soc_core_tables.py`,
`sample-data/*`, `tests/test_ingest.py`

## 4. Іске қосу және тексеру
```bash
docker compose exec backend python -m app.cli seed-demo
curl -X POST http://127.0.0.1:8000/api/v1/ingest/linux -H "X-API-Key: $INGEST_API_KEY" \
     -H 'Content-Type: application/json' \
     -d '{"host":"web1","lines":["Dec  8 10:00:00 web1 sshd[1]: Failed password for root from 203.0.113.9 port 1 ssh2"]}'
```
Сол сұрауды қайта жіберсеңіз, `duplicates: 1` болады. Тест: `pytest tests/test_ingest.py`.

## 5. Не үйрену керек?
Лог нормализациясы, идемпотенттік, API кілті мен JWT айырмасы, кіріс деректерді шектеу (DoS-тан қорғаныс),
PostgreSQL `INET`/`JSONB` типтері, индекстер (уақыт, IP, түр бойынша іздеу жылдамдығы).
