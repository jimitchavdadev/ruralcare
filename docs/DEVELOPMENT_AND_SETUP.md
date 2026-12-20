# Development and Setup — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `POSTGRES_PORT`
- `REDIS_PORT`
- `API_PORT`
- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET`

## 2. Setup Instructions (from `README.md`)
# RuralCare: Rural Healthcare Network

RuralCare connects rural clinics with district hospitals despite intermittent connectivity using offline-first Drift/SQLite patient registration, asynchronous batch sync with version conflict resolution, referral workflows, WebRTC teleconsultation signaling, medicine availability tracking, and clinic dashboards.

## Technology Stack
- **Mobile**: Flutter, Dart, Drift (SQLite), `flutter_webrtc`, `web_socket_channel`
- **Backend**: FastAPI, Python 3.14, SQLAlchemy 2, PostgreSQL 16 (`5507`), Redis 7 (`6387`), WebSockets
- **Testing**: Pytest + FastAPI TestClient, `flutter_test`

## Quick Start
```bash
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.host.yml up -d postgres redis

cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8107
```

