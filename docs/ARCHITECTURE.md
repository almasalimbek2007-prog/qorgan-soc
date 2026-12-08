# QORǴAN SOC — Architecture

Educational, defensive Security Operations Center (SOC) platform.
All attack simulations run **only** inside the isolated `lab/` environment.

## 1. High-level view

```
 ┌──────────────┐   ┌──────────────┐
 │ Windows host │   │  Linux host  │      (lab VMs / containers only)
 │ Wazuh agent  │   │ Wazuh agent  │
 └──────┬───────┘   └──────┬───────┘
        │  1514/tcp         │
        ▼                   ▼
 ┌─────────────────────────────────┐
 │       Wazuh manager (+API)      │  rules, decoders, alerts.json
 └──────────────┬──────────────────┘
                │ pull (Wazuh API / alerts file)  or  push (HTTP ingest)
                ▼
 ┌─────────────────────────────────┐        ┌──────────────┐
 │  QORǴAN backend (FastAPI)       │◄──────►│ PostgreSQL   │
 │  • auth & RBAC                  │  SQL   │ users,events │
 │  • ingestion + normalization    │        │ alerts,      │
 │  • detection engine             │        │ incidents,   │
 │  • alerts / incidents           │        │ audit log    │
 │  • IP investigation, reports    │        └──────────────┘
 └──────────────┬──────────────────┘
                │ REST /api/v1 (JWT)
                ▼
 ┌─────────────────────────────────┐
 │  QORǴAN frontend (React + TS)   │  dashboard, events, alerts,
 │  served by nginx                │  incidents, IP lookup, reports
 └─────────────────────────────────┘
```

## 2. Backend layering

| Layer | Folder | Responsibility |
|-------|--------|----------------|
| API | `app/api/routes` | HTTP endpoints, request/response validation (Pydantic) |
| Dependencies | `app/api/deps.py` | DB session, current user, role guards |
| Services | `app/services` | Business logic (auth, ingestion, detection, …) |
| Models | `app/models` | SQLAlchemy ORM tables |
| Schemas | `app/schemas` | Pydantic DTOs — the only data shape exposed over HTTP |
| Core | `app/core` | Settings (env vars), security primitives (hashing, JWT) |
| DB | `app/db` | Engine/session, declarative base |
| Migrations | `alembic/` | Versioned schema changes |

Rule: routes never talk SQL directly for business logic; they call services.

## 3. Roles (RBAC)

| Role | Can do |
|------|--------|
| `admin` | everything + user management + settings |
| `analyst` | read events, triage alerts, manage incidents, run investigations |
| `viewer` | read-only dashboards, events, alerts, reports |

## 4. Data model (planned)

- `users` — accounts, role, argon2id hash, lockout counters
- `security_events` — normalized log events (timestamp, host, os, source, event_type, user, src_ip, severity, raw JSON)
- `alerts` — detection results (rule, severity, status, related events, src_ip)
- `incidents` — grouped alerts with assignee, status, timeline notes
- `audit_log` — who did what in the platform

## 5. Severity model

| Level | Example |
|-------|---------|
| Critical | successful login right after brute-force from same IP; privilege escalation |
| High | brute-force (≥10 failures / 5 min); login from blacklisted IP |
| Medium | several failures; login at unusual hour / new country |
| Low | single failed login, informational |

## 6. Security principles

- Secrets only from environment variables (`.env` never committed; `.env.example` provided).
- Passwords hashed with **argon2id**; never returned by the API.
- JWT (HS256) short-lived access tokens; secret ≥ 32 chars enforced at startup.
- Account lockout after repeated failed logins.
- All input validated with Pydantic (types, lengths, enums, IP addresses).
- Least privilege via role dependencies on every endpoint.

## 7. Module roadmap

| # | Module | Status |
|---|--------|--------|
| 0 | Environment inspection, architecture, skeleton | ✅ |
| 1 | Backend core + authentication & roles | ✅ |
| 2 | Security event storage + ingestion API + sample events | ⏳ |
| 3 | Windows/Linux log normalization + Wazuh integration | ⏳ |
| 4 | Detection engine: brute-force, suspicious login, severity | ⏳ |
| 5 | Alerts & incident management | ⏳ |
| 6 | Search/filtering + IP investigation | ⏳ |
| 7 | Reports | ⏳ |
| 8 | React frontend (dashboard, responsive UI) | ⏳ |
| 9 | Docker Compose full stack + isolated attack lab | ⏳ |
