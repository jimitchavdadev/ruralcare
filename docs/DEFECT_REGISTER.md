# Defect Register — RuralCare

| ID | Description | Severity | Affected Feature | Root Cause | Reproduction | Actual Fix | Verification Test | Status |
|---|---|---|---|---|---|---|---|---|
| RC-001 | `test_offline_sync_conflict_detection_and_resolution` failed on second run | P1 | Offline Sync Tests | Hardcoded `pat-offline-1` polluted DB across runs | Run `pytest` twice | Switched to `uuid.uuid4()` per run (`test_ruralcare.py`) | `pytest` (`3/3` pass) | Fixed |
| RC-002 | Missing Pydantic bounds/enums & FK existence checks caused `500` `IntegrityError`s | P1 | Sync, Referrals, Stock | Unbounded `int`/`str` fields; no `Clinic`/`Patient` checks | Send negative `age`/`quantity` or unknown `patient_id` | Added `schemas.py` (`Field` bounds, `Literal` enums) & `404` FK checks | `test_ruralcare.py` (`422`/`404`) | Fixed |
| RC-003 | `clinic_dashboard` counted global `SyncConflict`s; deprecated `@app.on_event`; `main.py` >200L | P2 | Dashboard & Code Quality | Global query; FastAPI deprecated hook; 252L file | Inspect `main.py` | Scoped conflicts to clinic patients; switched to `lifespan`; split `schemas.py` & `routes_sync.py` | `pytest` & `wc -l` | Fixed |
| RC-004 | No authentication or authorization on API or WebSocket endpoints | P2 | Security | Outside baseline RuralCare spec | Inspect `main.py` & `routes_sync.py` | Documented in `SECURITY_AUDIT.md` | Inspected | Open (Recommended) |
