# QORǴAN SOC

Educational, defensive **Security Operations Center** platform (university Information Security
graduation project). React + TypeScript · FastAPI · PostgreSQL · Wazuh · Docker Compose.

> ⚠️ Attack simulations are only allowed inside the isolated `lab/` environment.
> Never run them against systems you do not own.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design and module roadmap, and
`docs/modules/` for per-module learning notes (Kazakh).

## Quick start (Docker)

```bash
cp .env.example .env            # then edit every secret
docker compose up --build -d
docker compose exec backend python -m app.cli create-admin admin admin@example.com
# API docs: http://127.0.0.1:8000/api/docs
```

## Local development (backend)

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://qorgan:<pw>@127.0.0.1:5432/qorgan
export JWT_SECRET_KEY=$(python3 -c "import secrets;print(secrets.token_urlsafe(48))")
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

## Tests

Tests run against a **disposable** PostgreSQL database (it is wiped):

```bash
cd backend
TEST_DATABASE_URL=postgresql+psycopg://qorgan:<pw>@127.0.0.1:5432/qorgan_test .venv/bin/pytest
```
