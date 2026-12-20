# API and Integrations — RuralCare: Rural Healthcare Network (H07)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. API Architecture
JSON-over-HTTP REST API serving the frontend application and automated test clients.

## 2. Detected Endpoints
- `GET /api/health`
- `GET /api/clinics/{clinic_id}/dashboard`
- `POST /api/sync/push`
- `POST /api/sync/conflicts/{conflict_id}/resolve`
- `POST /api/referrals`
- `PATCH /api/referrals/{ref_id}/status`
- `GET /api/medicines`
- `PATCH /api/medicines/{med_id}`

## 3. Validation & Error Responses
- Malformed JSON or missing required parameters return `400 Bad Request` or `422 Unprocessable Entity`.
- Missing resources return `404 Not Found`.
