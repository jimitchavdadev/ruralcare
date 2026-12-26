# RuralCare — Offline-First Rural Clinic Sync & Teleconsultation Backend

![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.14-009688?style=flat-square&logo=fastapi&logoColor=white)
![Flutter](https://img.shields.io/badge/Flutter-Mobile%20Client%20(Unverified%20in%20Headless%20Host)-02569B?style=flat-square&logo=flutter&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7%20Room%20State-DC382D?style=flat-square&logo=redis&logoColor=white)
![WebRTC](https://img.shields.io/badge/WebSockets-WebRTC%20Signaling-333333?style=flat-square)

**RuralCare** connects rural primary health clinics with district hospitals across intermittent connectivity. Its **FastAPI** backend provides versioned optimistic-concurrency **offline batch synchronization with conflict detection/resolution**, district **referral tracking**, rural **medicine stock updates**, and **WebSocket WebRTC teleconsultation signaling**, paired with a **Flutter + Drift (SQLite)** mobile client.

---

## Table of Contents

- [Real-World Problem & Value Proposition](#real-world-problem--value-proposition)
- [Key Capabilities](#key-capabilities)
- [Mobile UI Verification Notice](#mobile-ui-verification-notice)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Major Workflows](#major-workflows)
- [Core Modules & Directory Structure](#core-modules--directory-structure)
- [Database & Data Model Overview](#database--data-model-overview)
- [API & Integration Overview](#api--integration-overview)
- [Authentication & Security Approach](#authentication--security-approach)
- [Installation & Local Setup](#installation--local-setup)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Running Automated Tests](#running-automated-tests)
- [Verification Results](#verification-results)
- [Limitations & Known Issues](#limitations--known-issues)
- [Development Roadmap](#development-roadmap)
- [Documentation Index](#documentation-index)
- [Contributing](#contributing)

---

## Real-World Problem & Value Proposition

Rural health posts frequently lose cellular connectivity for hours at a time while registering patients, issuing district hospital referrals, and dispensing essential medicines. RuralCare addresses this through:

- **Optimistic-Concurrency Batch Sync**: Clients push offline mutations with `baseVersion`; if the server record advanced, the backend logs a `SyncConflict` instead of silently overwriting clinical state.
- **Explicit Conflict Resolution**: Clinic supervisors resolve conflicts via `KEEP_SERVER` or `ACCEPT_CLIENT` (`POST /api/sync/conflicts/{id}/resolve`), incrementing versions atomically.
- **Low-Overhead WebRTC Signaling**: WebSocket rooms (`/ws/teleconsult/{room_id}`) relay SDP offers/answers and ICE candidates while tracking active peers in Redis.

---

## Key Capabilities

| Capability | Description | Verification Status |
|---|---|---|
| **Offline Sync & Conflict Engine** | Batch push (`POST /api/sync/push`) with version mismatch detection and server/client resolution. | Verified (Pytest + Live PG) |
| **District Referrals** | Create and track patient referrals with clinic/patient FK `404` validation. | Verified (Pytest + Live PG) |
| **Medicine Availability Tracking** | Update clinic medicine stock levels with Pydantic enum/bounds validation. | Verified (Pytest + Live PG) |
| **Clinic Dashboard** | Aggregated patient, referral, stock, and clinic-scoped `unresolvedConflicts` summary. | Verified (Pytest + Live PG) |
| **WebRTC Signaling Relay** | Real-time WebSocket signaling with Redis peer tracking. | Verified (FastAPI `TestClient` WS) |
| **Flutter Drift Client (`mobile/`)** | Offline SQLite patient registration and sync UI (`clinic_home_screen.dart`). | Inspected statically only (no Flutter SDK on host) |

---

## Mobile UI Verification Notice

RuralCare's client (`mobile/`) is written in **Flutter / Dart**. Because the Flutter SDK and Android/iOS emulators are **not** installed on the verification host, `flutter test` could not be executed and live mobile screenshots were **not** captured. All backend claims below are backed by live Pytest + PostgreSQL + Redis + WebSocket execution.

---

## Technology Stack

- **Backend**: FastAPI, Python 3.14, SQLAlchemy 2, Pydantic v2, Uvicorn, WebSockets
- **Mobile**: Flutter, Dart, Drift (SQLite), `flutter_webrtc`, `web_socket_channel` *(statically inspected; uncompiled on host)*
- **Data**: PostgreSQL 16 (`5507`), Redis 7 (`6387`)
- **Testing**: Pytest + FastAPI `TestClient`, `flutter_test` *(unexecuted on host)*

---

## System Architecture

```mermaid
flowchart LR
    MOB["Flutter + Drift Mobile App"] -->|Batch Sync & REST| API["FastAPI Backend (:8107)"]
    MOB <-->|WebRTC Signaling WS| WS["/ws/teleconsult/{room_id}"]
    API --> PG[("PostgreSQL 16 (:5507)")]
    WS --> REDIS[("Redis 7 Peer Set (:6387)")]
```

---

## Major Workflows

1. **Offline Push -> Conflict Detection -> Resolution**:
   - Mobile client pushes patient mutations with `baseVersion`. If `client.baseVersion < server.version`, backend records a `SyncConflict` (`RESOLVED=False`) and returns conflict details.
   - Resolving with `ACCEPT_CLIENT` applies the client payload and increments `version`; `KEEP_SERVER` retains server state.
2. **Teleconsultation Signaling**:
   - Peers connect to `/ws/teleconsult/{room_id}`, register in Redis (`room:{id}:peers`), and exchange WebRTC signaling frames.

---

## Core Modules & Directory Structure

```text
ruralcare/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI lifespan, dashboard, referrals, stock, WS
│   │   ├── schemas.py               # Pydantic schemas, Field bounds & Literal enums
│   │   ├── routes_sync.py           # Offline batch sync push & conflict resolution
│   │   ├── models.py                # SQLAlchemy Clinic, Patient, SyncConflict, Referral, Stock
│   │   └── database.py              # Engine, session & Redis setup
│   └── tests/test_sync_and_ws.py    # Live PG/Redis/WS Pytest suite
├── mobile/                          # Flutter + Drift client (static inspection only)
├── docs/                            # Audit, architecture, security & test reports
├── docker-compose.yml               # Postgres (:5507) & Redis (:6387)
└── docker-compose.host.yml          # Host-network override
```

---

## Database & Data Model Overview

SQLAlchemy models (`backend/app/models.py`):
- `Clinic`, `Patient` (versioned for optimistic concurrency), `SyncConflict`, `Referral`, `MedicineStock`

---

## API & Integration Overview

- `GET /api/health` — Database & Redis readiness probe
- `GET /api/clinics/{clinic_id}/dashboard` — Clinic summary + clinic-scoped `unresolvedConflicts`
- `POST /api/sync/push` — Batch offline mutation sync with conflict detection
- `POST /api/sync/conflicts/{conflict_id}/resolve` — Resolve conflict (`KEEP_SERVER` | `ACCEPT_CLIENT`)
- `POST /api/referrals` — Create district hospital referral (`404` if patient/clinic missing)
- `PATCH /api/medicine-stock` — Update medicine availability
- `WS /ws/teleconsult/{room_id}` — WebRTC signaling relay

---

## Authentication & Security Approach

- **Implemented Controls**: Parameterized SQLAlchemy ORM queries, Pydantic `Field` bounds and `Literal` enums, and `404` foreign-key existence checks.
- **Critical Gap**: **No authentication or authorization** is currently implemented on REST or WebSocket endpoints—any network client can push sync batches, resolve conflicts, or update clinic stock.

---

## Installation & Local Setup

```bash
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.host.yml up -d postgres redis

cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

---

## Environment Configuration

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_PORT` | `5507` | PostgreSQL port |
| `REDIS_PORT` | `6387` | Redis port |
| `API_PORT` | `8107` | FastAPI & WebSocket port |
| `DATABASE_URL` | `postgresql+psycopg2://ruralcare:ruralcare_dev_secret@127.0.0.1:5507/ruralcare` | SQLAlchemy URL |
| `REDIS_URL` | `redis://127.0.0.1:6387/0` | Redis URL |

---

## Running the Application

```bash
# Start FastAPI + WebSocket backend (http://127.0.0.1:8107)
cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8107

# Flutter mobile client (requires Flutter SDK + Android/iOS emulator)
cd mobile && flutter pub get && flutter run
```

---

## Running Automated Tests

```bash
# Backend Pytest suite (requires running Postgres & Redis)
cd backend && .venv/bin/python -m pytest -v

# Flutter tests (requires Flutter SDK)
cd ../mobile && flutter test
```

---

## Verification Results

- **Backend Pytest (`pytest -v`)**: `3/3` tests passed against live PostgreSQL and Redis (offline sync conflict detection & resolution, referrals/stock, and WebSocket signaling).
- **Not Executed**: `flutter test` and live mobile UI verification could not run because the Flutter SDK is absent on the host.
- **Audit Gate**: **C — Functional with Significant Quality Issues** (backend verified `3/3`, but Flutter client is unverified at runtime and API lacks authentication; see [FINAL_QUALITY_REPORT.md](docs/FINAL_QUALITY_REPORT.md)).

---

## Limitations & Known Issues

- **No API/WebSocket Authentication**: Endpoints are completely unauthenticated; clinic-scoped JWT auth is required before any multi-clinic deployment.
- **Unverified Flutter Client**: `mobile/` has not been compiled or tested against the backend in this environment.
- **Single-Worker WebSocket State**: `active_rooms` uses an in-memory Python dictionary, limiting horizontal scaling without Redis Pub/Sub fan-out.
- **No Alembic Migrations**: Uses `create_all` on startup instead of versioned migrations.

---

## Development Roadmap

1. Add clinic-scoped JWT authentication, CORS allowlist, and rate limiting.
2. Run `flutter test` and Flutter-to-FastAPI integration tests on a Flutter SDK / Android emulator runner.
3. Back WebSocket room broadcasting with Redis Pub/Sub and add Alembic migrations.

---

## Documentation Index

- [Initial Audit Report](docs/AUDIT_REPORT.md) · [Feature Verification Matrix](docs/FEATURE_VERIFICATION_MATRIX.md) · [Defect Register](docs/DEFECT_REGISTER.md)
- [Security Audit](docs/SECURITY_AUDIT.md) · [Code Quality Report](docs/CODE_QUALITY_REPORT.md) · [E2E Test Report](docs/E2E_TEST_REPORT.md)
- [Remediation Report](docs/REMEDIATION_REPORT.md) · [Final Quality Report](docs/FINAL_QUALITY_REPORT.md)

---

## Contributing

1. Branch from `dev` (`git checkout -b feat/<topic>`).
2. Keep FastAPI and Dart modules concise (`<=200` lines).
3. Run `pytest` (and `flutter test` where Flutter is installed) before opening a pull request.

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
