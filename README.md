# QORǴAN SOC

Educational, defensive **Security Operations Center** platform for a university Information Security
graduation project: log collection (Windows, Linux, Wazuh) → normalization → storage → rule-based
detection → alerts & incidents → investigation & reports.

**Stack:** React 19 + TypeScript (Vite) · Python 3.12 FastAPI · PostgreSQL 16 · Alembic · Wazuh · Docker Compose

> ⚠️ Attack simulations are only allowed inside the isolated `lab_net` Docker network. The simulator
> refuses any target other than `lab-target` inside `172.31.250.0/24`. Never run attacks against systems
> you do not own.

| Docs | |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | design, data model, detection rules, networks |
| [docs/DEMO.md](docs/DEMO.md) | step-by-step defense demonstration scenario |
| [docs/modules/](docs/modules/) | per-module learning notes (in Kazakh) |

![Dashboard](docs/screenshots/dashboard.png)

## Features

- **Auth & RBAC** – argon2id passwords, JWT, roles `admin` / `analyst` / `viewer`, account lockout, audit log
- **Log collection** – Linux auth.log (collector), Windows Security log (PowerShell shipper), Wazuh alerts
  (custom integration or alerts.json import), generic JSON API
- **Detection** – brute force, password spraying, success after brute force, off-hours & new-source logins,
  watchlist IPs, log clearing, privileged group changes, new accounts/services, high-level Wazuh alerts
- **Severity** – Critical / High / Medium / Low for events and alerts; MITRE ATT&CK mapping
- **Alerts & incidents** – triage, assignment, bulk actions, incidents with notes and lifecycle
- **Search** – events and alerts by text, host, user, IP/CIDR, OS, type, severity, time range
- **IP investigation** – risk score, timeline, targeted accounts, hosts, related alerts, watchlist
- **Reports** – JSON, CSV (formula-injection safe), printable HTML → PDF, with recommendations
- **Telegram notifications** – one batched message per detection run for alerts at/above a chosen
  severity (default High), configured by admins in the UI; bot token kept only in the environment
- **Responsive UI** – dark SOC dashboard, works on phones (collapsible menu)

## Quick start (Docker)

```bash
cp .env.example .env        # then replace EVERY secret (python -c "import secrets;print(secrets.token_urlsafe(48))")
docker compose up --build -d
docker compose exec backend python -m app.cli create-admin admin admin@example.com   # asks for a password
docker compose exec backend python -m app.cli seed-demo                               # demo dataset
```

Open **http://127.0.0.1:8080** (UI) · API docs: http://127.0.0.1:8000/api/docs

### Deploy online (Render.com, free tier)

1. https://dashboard.render.com → **New → Blueprint** → connect GitHub → select this repository.
2. Render reads `render.yaml`: one Docker web service (React UI + API) + a PostgreSQL database.
   Secrets (`JWT_SECRET_KEY`, `INGEST_API_KEY`) are generated automatically.
3. Enter **ADMIN_PASSWORD** when asked (12+ chars, upper, lower, digit, symbol) → **Apply**.
4. After the build (~5 min) open `https://qorgan-soc-XXXX.onrender.com` and log in as `admin`.
   Demo data is loaded on first start (`SEED_DEMO=true`).

The root `Dockerfile` is the same single-container image for any other host
(`docker build -t qorgan . && docker run -e DATABASE_URL=... -e JWT_SECRET_KEY=... -p 8000:8000 qorgan`).
Note: the free Render instance sleeps after inactivity (first request takes ~1 min) and the free
database expires after a limited time — fine for a demo, not for production.

### Isolated attack lab

```bash
docker compose --profile lab up --build -d                       # lab-target (sshd + collector)
docker compose --profile lab run --rm lab-attacker bruteforce    # -> BRUTE_FORCE (high)
docker compose --profile lab run --rm lab-attacker spray         # -> PASSWORD_SPRAY (high)
docker compose --profile lab run --rm lab-attacker compromise    # -> BRUTE_FORCE_SUCCESS (critical)
```

### Wazuh

* **Existing Wazuh:** copy `lab/wazuh/custom-qorgan*` to `/var/ossec/integrations/` and add
  `lab/wazuh/ossec-integration.xml` to `ossec.conf` (with your `INGEST_API_KEY`).
* **Bulk import:** `QORGAN_URL=… QORGAN_API_KEY=… python collector/qorgan_collector.py --mode wazuh --file alerts.json --once`
* `docker compose --profile wazuh up -d` starts a Wazuh manager with the integration scripts mounted.

### Shipping real logs

```bash
# Linux host
QORGAN_URL=http://soc:8000 QORGAN_API_KEY=... python3 collector/qorgan_collector.py --mode linux --file /var/log/auth.log
# Windows host (PowerShell as Administrator)
$env:QORGAN_URL="http://soc:8000"; $env:QORGAN_API_KEY="..."; .\collector\windows\Send-QorganEvents.ps1 -Follow
```

## Local development

```bash
# backend
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://qorgan:<pw>@127.0.0.1:5432/qorgan
export JWT_SECRET_KEY=$(python3 -c "import secrets;print(secrets.token_urlsafe(48))")
.venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:app --reload
# frontend (proxies /api to :8000)
cd frontend && npm install && npm run dev     # http://localhost:5173
```

## Tests

```bash
cd backend && TEST_DATABASE_URL=postgresql+psycopg://qorgan:<pw>@127.0.0.1:5432/qorgan_test .venv/bin/pytest   # 63 tests, DB is wiped
cd frontend && npm test && npm run build                                                                    # 9 tests + type check
```

CI runs both on every push (`.github/workflows/ci.yml`).

## Project layout

```
backend/   FastAPI app (api/, services/, services/detection/, parsers/, models/, schemas/), alembic/, tests/
frontend/  React + TS UI (pages/, components/, api/, auth/), nginx.conf
collector/ Linux/Wazuh log shipper (stdlib Python) and Windows PowerShell shipper
lab/       isolated attack lab (target, attacker simulator) and Wazuh integration
sample-data/ deterministic demo logs (RFC 5737 documentation IPs only) + generator
docs/      architecture, demo script, Kazakh learning notes
```
