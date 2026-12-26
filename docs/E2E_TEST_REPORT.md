# End-to-End Test Report — RuralCare

- **Backend Live Integration (`backend/tests/test_ruralcare.py` against Postgres `5507` + Redis `6387`):** **3/3 passed** — health/dashboard (`200`/`404`), offline sync + conflict detection + `ACCEPT_CLIENT` resolution + `422`/`404` bounds/FK validation, referral create/status (`404`/`422`), medicine stock update (`422` negative), and 2-peer WebSocket teleconsultation signaling relay.
- **Flutter Mobile (`mobile/`):** Not executed because `flutter`/`dart` SDK is not installed in this Linux environment.
