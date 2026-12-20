# Codebase Guide — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **20**

```text
.env
.env.example
.gitignore
CHANGELOG.md
DECISIONS.md
PROJECT_STATUS.md
README.md
TESTING.md
docker-compose.host.yml
docker-compose.yml
backend/requirements.txt
backend/app/main.py
backend/app/models.py
backend/tests/test_ruralcare.py
mobile/pubspec.yaml
mobile/lib/main.dart
mobile/lib/data/local_database.dart
mobile/lib/logic/sync_engine.dart
mobile/lib/ui/clinic_home_screen.dart
mobile/test/sync_conflict_test.dart
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- `mobile/lib/main.dart`
- **Test suites:**
- `backend/tests/test_ruralcare.py`

## 3. Dependency Management
- **Backend packages:** fastapi, httpx, psycopg2-binary, pydantic, pytest, redis, sqlalchemy, uvicorn[standard]
- **Frontend packages:** flutter/dart
