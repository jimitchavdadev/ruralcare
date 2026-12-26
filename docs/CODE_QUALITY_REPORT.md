# Code Quality & Architecture Report — RuralCare

Split `backend/app/main.py` (`252` -> `124` lines) into `app/schemas.py` (`37` lines) and `app/routes_sync.py` (`109` lines), replacing deprecated `@app.on_event("startup")` with `lifespan`. All Python and Dart source files are under 125 lines.
