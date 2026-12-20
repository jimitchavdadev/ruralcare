# RuralCare Testing

- **Backend (`backend/tests/test_ruralcare.py`)**: Verifies live PostgreSQL + Redis healthcheck, clinic dashboard low-stock metrics, offline sync push + stale version conflict creation + `ACCEPT_CLIENT` resolution, referral lifecycle, and WebRTC WebSocket offer relay.
- **Mobile (`mobile/test/sync_conflict_test.dart`)**: Unit test for `SyncEngine` using `flutter_test` and `MockClient`.
