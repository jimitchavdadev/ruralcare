# Security Audit — RuralCare

- **Verified Controls:** SQLAlchemy parameterized queries, Pydantic `Field` bounds (`age 0..130`, `quantity 0..1000000`) and `Literal` enum validation, `404` FK guards preventing `IntegrityError` leaks.
- **Unresolved Risks:** All REST and WebSocket endpoints are unauthenticated in this baseline architecture; add clinic-scoped JWT auth, WSS TLS, and CORS restrictions before production use.
