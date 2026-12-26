import uuid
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
    assert client.get("/api/clinics/unknown-clinic/dashboard").status_code == 404


def test_offline_sync_conflict_detection_and_resolution():
    pat_id = f"pat-offline-{uuid.uuid4().hex[:8]}"
    push1 = client.post("/api/sync/push", json={
        "patients": [{
            "id": pat_id,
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
            "id": pat_id,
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

    resolve = client.post(f"/api/sync/conflicts/{conflicts[0]['conflictId']}/resolve", json={"strategy": "ACCEPT_CLIENT"})
    assert resolve.status_code == 200
    assert resolve.json()["resolution"] == "ACCEPT_CLIENT"

    # Validation & FK checks
    assert client.post("/api/sync/push", json={
        "patients": [{"id": "pat-bad", "clinic_id": "clinic-north", "full_name": "X", "age": -5, "symptoms": "None", "base_version": 0}]
    }).status_code == 422
    assert client.post("/api/sync/push", json={
        "patients": [{"id": f"pat-{uuid.uuid4().hex[:6]}", "clinic_id": "no-such-clinic", "full_name": "Valid Name", "age": 30, "symptoms": "Fever", "base_version": 0}]
    }).status_code == 404


def test_referral_medicine_and_webrtc_signaling():
    assert client.post("/api/referrals", json={
        "patient_id": "nonexistent-pat",
        "from_clinic_id": "clinic-north",
        "to_hospital_id": "hosp-central",
        "urgency": "URGENT",
        "clinical_summary": "Missing patient check",
    }).status_code == 404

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
    assert client.patch(f"/api/referrals/{ref_id}/status", json={"status": "BOGUS"}).status_code == 422

    assert client.patch("/api/medicines/med-1", json={"quantity": -1}).status_code == 422
    med_upd = client.patch("/api/medicines/med-1", json={"quantity": 18})
    assert med_upd.status_code == 200
    assert med_upd.json()["quantity"] == 18

    with client.websocket_connect("/ws/teleconsult/room-101") as ws1:
        with client.websocket_connect("/ws/teleconsult/room-101") as ws2:
            ws1.send_text('{"type":"offer","sdp":"v=0..."}')
            received = ws2.receive_text()
            assert '"type":"offer"' in received
