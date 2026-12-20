from fastapi.testclient import TestClient
from app.main import app, seed_if_empty
from app.models import SessionLocal

with SessionLocal() as db:
    seed_if_empty(db)

client = TestClient(app)


def test_health_and_clinic_dashboard():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["redis"] is True

    dash = client.get("/api/clinics/clinic-north/dashboard")
    assert dash.status_code == 200
    assert dash.json()["lowStockCount"] >= 1


def test_offline_sync_conflict_detection_and_resolution():
    # Create offline patient
    push1 = client.post("/api/sync/push", json={
        "patients": [{
            "id": "pat-offline-1",
            "clinic_id": "clinic-north",
            "full_name": "Meera Singh",
            "age": 42,
            "symptoms": "Chest tightness",
            "base_version": 0,
        }]
    })
    assert push1.status_code == 200
    assert len(push1.json()["synced"]) == 1

    # Push with stale base_version=0 -> conflict recorded
    push_stale = client.post("/api/sync/push", json={
        "patients": [{
            "id": "pat-offline-1",
            "clinic_id": "clinic-north",
            "full_name": "Meera Singh",
            "age": 42,
            "symptoms": "Chest tightness + dizziness",
            "base_version": 0,
        }]
    })
    assert push_stale.status_code == 200
    conflicts = push_stale.json()["conflicts"]
    assert len(conflicts) == 1

    # Resolve conflict with ACCEPT_CLIENT
    resolve = client.post(f"/api/sync/conflicts/{conflicts[0]['conflictId']}/resolve", json={"strategy": "ACCEPT_CLIENT"})
    assert resolve.status_code == 200
    assert resolve.json()["resolution"] == "ACCEPT_CLIENT"


def test_referral_and_webrtc_signaling():
    ref = client.post("/api/referrals", json={
        "patient_id": "pat-rural-1",
        "from_clinic_id": "clinic-north",
        "to_hospital_id": "hosp-central",
        "urgency": "URGENT",
        "clinical_summary": "Needs chest X-ray at district hospital",
    })
    assert ref.status_code == 201
    ref_id = ref.json()["id"]

    upd = client.patch(f"/api/referrals/{ref_id}/status", json={"status": "ACCEPTED"})
    assert upd.status_code == 200
    assert upd.json()["status"] == "ACCEPTED"

    with client.websocket_connect("/ws/teleconsult/room-101") as ws1:
        with client.websocket_connect("/ws/teleconsult/room-101") as ws2:
            ws1.send_text('{"type":"offer","sdp":"v=0..."}')
            received = ws2.receive_text()
            assert '"type":"offer"' in received
