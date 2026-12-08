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
| 2 | Security event storage + ingestion API + sample events | ✅ |
| 3 | Windows/Linux log normalization + Wazuh integration | ✅ |
| 4 | Detection engine: brute-force, suspicious login, severity | ✅ |
| 5 | Alerts & incident management | ✅ |
| 6 | Search/filtering + IP investigation | ✅ |
| 7 | Reports | ✅ |
| 8 | React frontend (dashboard, responsive UI) | ✅ |
| 9 | Docker Compose full stack + isolated attack lab | ✅ |

## 8. Detection rules (implemented)

| Rule | Trigger (defaults, configurable in `.env`) | Severity | MITRE |
|------|-----------|----------|-------|
| `BRUTE_FORCE` | ≥10 failed logins from one IP in 5 min | High | T1110.001 |
| `PASSWORD_SPRAY` | one IP fails against ≥5 different accounts in 10 min | High | T1110.003 |
| `ACCOUNT_TARGETED` | ≥5 failures for one account from ≥2 IPs in 10 min | Medium | T1110 |
| `BRUTE_FORCE_SUCCESS` | successful login from an IP with ≥5 failures in the previous 10 min | Critical | T1110 |
| `OFF_HOURS_LOGIN` | successful login 00:00–06:00 local time (`TIMEZONE`) | Medium | T1078 |
| `NEW_SOURCE_LOGIN` | user logs in from an external IP never seen for that user | Medium | T1078 |
| `WATCHLIST_IP` | login attempt / success from a watchlisted IP or CIDR | Medium / High | T1078 |
| `LOG_CLEARED` | Windows 1102 | Critical | T1070.001 |
| `PRIV_GROUP_CHANGE` | Windows 4728/4732/4756, Linux add to sudo/wheel | High | T1098 |
| `ACCOUNT_CREATED` | Windows 4720, Linux useradd | Medium | T1136 |
| `SERVICE_INSTALLED` | Windows 7045 | Medium | T1543.003 |
| `WAZUH_HIGH` | Wazuh alert level ≥8 not covered by another rule | High / Critical | — |

Alerts are **deduplicated**: an open alert with the same rule and key (IP, user@host…) absorbs new
events instead of creating duplicates, and escalates its severity if a worse finding appears.

## 9. Data flow of one log line

```
"Failed password for root from 203.0.113.45"   (collector / Wazuh / API)
   → POST /api/v1/ingest/linux   (X-API-Key, Pydantic validation, ≤1000 lines)
   → parsers/linux.py            → NormalizedEvent(event_type=login_failure, src_ip, user, host)
   → services/severity.py        → low (medium if user is root/admin)
   → security_events             (idempotent: external_id = hash of the line)
   → detection/engine.py         → BRUTE_FORCE alert (created or updated)
   → dashboard / alerts / reports
```

## 10. Network layout (Docker Compose)

| Network | Members | Purpose |
|---------|---------|---------|
| `soc` | db, backend, frontend | application; DB is never published to the host |
| `ingest` | backend, lab-target, wazuh-manager | log shipping only |
| `lab_net` (internal) | lab-attacker, lab-target | attack simulation; no internet, no route to the SOC |
