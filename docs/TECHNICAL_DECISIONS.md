# Technical Decisions — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# RuralCare Architectural Decisions
- **Optimistic Versioned Sync**: Patients carry an integer `version`; `POST /api/sync/push` compares `base_version` against the server version and records a `SyncConflict` row rather than silently overwriting concurrent edits.
- **WebRTC Signaling over FastAPI WebSockets**: Peer SDP/ICE relay runs over `/ws/teleconsult/{room_id}` with active peer counts tracked in Redis.

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.
