# System Architecture — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Architectural Style
RuralCare: Rural Healthcare Network follows a decoupled client-server architecture with a dedicated API backend, persistent datastore(s), and an interactive frontend client.

## 2. High-Level Architecture Diagram
```mermaid
flowchart LR
    User["User / Operator"] --> UI["Frontend Client (flutter/dart)"]
    UI -->|HTTP / JSON| API["Backend Service (fastapi, httpx, psycopg2-binary)"]
    API --> DB["Data Store (postgres:16-alpine, redis:7-alpine)"]
```

## 3. Component Responsibilities
- **Frontend:** Located in `mobile/lib/main.dart`, handles user workflows, forms, and live API state rendering.
- **Backend API:** Exposes REST/HTTP endpoints (8 detected) and executes domain logic.
- **Database & Infrastructure:** Provisioned via `docker-compose.yml` (postgres:16-alpine, redis:7-alpine).

## 4. Error Handling & Recovery
- Input validation errors return HTTP `400` / `422` JSON responses.
- Database schema initialization is idempotent on startup or migration execution.
