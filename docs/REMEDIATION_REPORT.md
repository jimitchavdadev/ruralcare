# Remediation Report — RuralCare

1. Extracted `app/schemas.py` with `Field` bounds and `Literal` enums for sync, referrals, and stock updates.
2. Extracted `app/routes_sync.py` and added `Clinic`/`Patient` FK existence checks returning `404` instead of `500` `IntegrityError`.
3. Replaced deprecated `@app.on_event("startup")` with FastAPI `lifespan` and scoped dashboard `unresolvedConflicts` to clinic patients.
4. Made `tests/test_ruralcare.py` idempotent with `uuid4()` and added `404`/`422` regression assertions.
