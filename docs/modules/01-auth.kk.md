# Модуль 0–1: Архитектура және аутентификация (қазақша оқу жазбасы)

## 1. Не жасалды?

- **Модуль 0:** орта тексерілді (Python 3.13, Node 22, PostgreSQL 16, Docker), жоба құрылымы мен
  архитектура құжаты (`docs/ARCHITECTURE.md`) жасалды.
- **Модуль 1:** FastAPI backend ядросы — пайдаланушылар кестесі, кіру (login), JWT токен,
  рөлдер (admin / analyst / viewer), аккаунтты бұғаттау, миграциялар және 22 автоматты тест.

## 2. Код қалай жұмыс істейді?

1. Пайдаланушы `POST /api/v1/auth/login` арқылы логин мен парольді жібереді.
2. **Pydantic** (`schemas/auth.py`) деректерді тексереді: ұзындығы, типі. Қате болса — `422`.
3. `services/auth_service.py` дерекқордан пайдаланушыны іздейді және парольді **argon2id**
   хешімен салыстырады. Пароль ешқашан ашық түрде сақталмайды.
4. Қате пароль → `failed_login_count` өседі. Шектен асса (әдепкі 5) — аккаунт 15 минутқа
   бұғатталады. Бұл — brute-force шабуылынан қорғаныс.
5. Жауап хабары әрқашан бірдей: «Invalid username or password». Сондықтан шабуылдаушы
   қандай логин бар екенін біле алмайды (*username enumeration* қорғанысы). Тіпті жоқ пайдаланушы
   үшін де жалған хеш тексеріледі — уақыт бойынша айырмашылық болмасын деп.
6. Сәтті кіргенде `core/security.py` **JWT** токен жасайды (`sub`=id, `role`, `exp`).
   Токен `JWT_SECRET_KEY` кілтімен қол қойылады; кілт ≥ 32 таңба болмаса, қосымша іске қосылмайды.
7. Әрбір қорғалған endpoint `api/deps.py` ішіндегі `get_current_user` арқылы токенді тексереді,
   ал `require_roles(...)` рөлді тексереді (жоқ болса — `403`). Бұл **RBAC** (рөлге негізделген қол жеткізу).
8. **Alembic** миграциялары кестелерді нұсқа бойынша жасайды (`alembic/versions/0001_create_users.py`).

## 3. Жасалған файлдар

```
.gitignore, .env.example, README.md, docker-compose.yml
docs/ARCHITECTURE.md, docs/modules/01-auth.kk.md
backend/requirements.txt, requirements-dev.txt, Dockerfile, .dockerignore, alembic.ini, pytest.ini
backend/alembic/env.py, script.py.mako, versions/0001_create_users.py
backend/app/main.py                 – FastAPI қосымшасы, CORS, қауіпсіздік header-лері
backend/app/cli.py                  – алғашқы admin жасау
backend/app/core/config.py          – .env баптаулары
backend/app/core/security.py        – argon2id, JWT
backend/app/db/base.py, session.py  – SQLAlchemy
backend/app/models/user.py          – User кестесі, UserRole
backend/app/schemas/auth.py, user.py – кіріс/шығыс валидациясы, пароль саясаты
backend/app/services/auth_service.py, user_service.py
backend/app/api/deps.py             – токен және рөл тексеру
backend/app/api/routes/health.py, auth.py, users.py
backend/tests/conftest.py, test_security.py, test_auth.py, test_users_rbac.py
```

## 4. Қалай іске қосу және тексеру?

```bash
cp .env.example .env                       # құпияларды өзгертіңіз!
docker compose up --build -d
docker compose exec backend python -m app.cli create-admin admin admin@example.com
```
Браузерде: `http://127.0.0.1:8000/api/docs` → `/auth/login` → токенді «Authorize» батырмасына қойыңыз.

Тесттер (бөлек, жойылатын тест дерекқоры керек):
```bash
cd backend
TEST_DATABASE_URL=postgresql+psycopg://user:pw@127.0.0.1:5432/qorgan_test .venv/bin/pytest
```

Қолмен тексеру идеялары:
- 5 рет қате пароль енгізіңіз → дұрыс пароль де 15 минут жұмыс істемейді.
- `viewer` рөлімен `GET /api/v1/users` → `403`.
- Токенсіз `GET /api/v1/auth/me` → `401`.

## 5. Студент не үйренуі керек?

- **Хештеу vs шифрлау:** пароль хешпен сақталады (argon2id — баяу, тұзды, GPU-ға төзімді).
- **JWT құрылымы:** header.payload.signature; payload шифрланбаған, тек қол қойылған — сондықтан
  оған құпия дерек салмаймыз.
- **Аутентификация vs авторизация:** «сен кімсің?» (401) және «саған рұқсат бар ма?» (403).
- **Least privilege** және RBAC.
- **Brute-force және enumeration** шабуылдарына қарсы қорғаныс.
- **Құпияларды кодта сақтамау:** `.env` + `.gitignore`.
- **Миграциялар** дерекқор схемасын git сияқты нұсқалайды.
- **Тесттер** қауіпсіздік талаптарын автоматты түрде дәлелдейді.
