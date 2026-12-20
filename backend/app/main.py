import json
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

import redis
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from .models import Base, Clinic, MedicineStock, Patient, Referral, SessionLocal, SyncConflict, engine

Base.metadata.create_all(bind=engine)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6387/0")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

app = FastAPI(title="RuralCare Network API", version="1.0.0")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_if_empty(db: Session) -> None:
    if db.query(Clinic).count() > 0:
        return
    db.add_all([
        Clinic(id="clinic-north", name="North Valley Rural Clinic", kind="RURAL_CLINIC", region="North District"),
        Clinic(id="hosp-central", name="Central District General Hospital", kind="DISTRICT_HOSPITAL", region="Central"),
    ])
    db.flush()
    db.add_all([
        Patient(id="pat-rural-1", clinic_id="clinic-north", full_name="Kiran Devi", age=34, symptoms="Persistent fever & cough", version=1),
        MedicineStock(id="med-1", clinic_id="clinic-north", medicine_name="Amoxicillin 500mg", quantity=12, reorder_level=20),
        MedicineStock(id="med-2", clinic_id="hosp-central", medicine_name="Amoxicillin 500mg", quantity=450, reorder_level=50),
        MedicineStock(id="med-3", clinic_id="clinic-north", medicine_name="ORS Packets", quantity=85, reorder_level=30),
    ])
    db.commit()


@app.on_event("startup")
def on_startup():
    with SessionLocal() as db:
        seed_if_empty(db)


class PatientSyncItem(BaseModel):
    id: str
    clinic_id: str
    full_name: str
    age: int
    symptoms: str
    base_version: int = 0


class SyncPushRequest(BaseModel):
    patients: List[PatientSyncItem] = []


class ResolveConflictRequest(BaseModel):
    strategy: str  # KEEP_SERVER | ACCEPT_CLIENT


class ReferralCreate(BaseModel):
    patient_id: str
    from_clinic_id: str
    to_hospital_id: str
    urgency: str
    clinical_summary: str


class ReferralStatusUpdate(BaseModel):
    status: str


class StockUpdate(BaseModel):
    quantity: int


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    redis_ok = bool(redis_client.ping())
    return {"status": "ok", "service": "ruralcare-api", "redis": redis_ok}


@app.get("/api/clinics/{clinic_id}/dashboard")
def clinic_dashboard(clinic_id: str, db: Session = Depends(get_db)):
    clinic = db.query(Clinic).filter(Clinic.id == clinic_id).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Clinic not found")
    patients = db.query(Patient).filter(Patient.clinic_id == clinic_id).all()
    referrals = db.query(Referral).filter(
        (Referral.from_clinic_id == clinic_id) | (Referral.to_hospital_id == clinic_id)
    ).all()
    medicines = db.query(MedicineStock).filter(MedicineStock.clinic_id == clinic_id).all()
    low_stock = [m for m in medicines if m.quantity <= m.reorder_level]
    conflicts = db.query(SyncConflict).filter(SyncConflict.resolution == "UNRESOLVED").all()
    return {
        "clinic": {"id": clinic.id, "name": clinic.name, "kind": clinic.kind},
        "patientCount": len(patients),
        "pendingReferrals": len([r for r in referrals if r.status == "PENDING"]),
        "lowStockCount": len(low_stock),
        "unresolvedConflicts": len(conflicts),
        "patients": [{"id": p.id, "full_name": p.full_name, "version": p.version, "symptoms": p.symptoms} for p in patients],
        "medicines": [{"id": m.id, "medicine_name": m.medicine_name, "quantity": m.quantity, "reorder_level": m.reorder_level} for m in medicines],
    }


@app.post("/api/sync/push")
def sync_push(payload: SyncPushRequest, db: Session = Depends(get_db)):
    synced = []
    conflicts = []
    now = datetime.now(timezone.utc)

    for item in payload.patients:
        existing = db.query(Patient).filter(Patient.id == item.id).first()
        if not existing:
            pat = Patient(
                id=item.id,
                clinic_id=item.clinic_id,
                full_name=item.full_name,
                age=item.age,
                symptoms=item.symptoms,
                version=1,
                updated_at=now,
            )
            db.add(pat)
            synced.append({"id": pat.id, "version": 1})
        elif existing.version == item.base_version:
            existing.full_name = item.full_name
            existing.age = item.age
            existing.symptoms = item.symptoms
            existing.version += 1
            existing.updated_at = now
            synced.append({"id": existing.id, "version": existing.version})
        else:
            conflict = SyncConflict(
                id=f"conf-{uuid.uuid4().hex[:8]}",
                entity_type="PATIENT",
                entity_id=existing.id,
                server_version=existing.version,
                client_base_version=item.base_version,
                client_payload=json.dumps(item.model_dump()),
                resolution="UNRESOLVED",
            )
            db.add(conflict)
            conflicts.append({
                "conflictId": conflict.id,
                "entityId": existing.id,
                "serverVersion": existing.version,
                "clientBaseVersion": item.base_version,
            })

    db.commit()
    return {"synced": synced, "conflicts": conflicts}


@app.post("/api/sync/conflicts/{conflict_id}/resolve")
def resolve_conflict(conflict_id: str, req: ResolveConflictRequest, db: Session = Depends(get_db)):
    if req.strategy not in ("KEEP_SERVER", "ACCEPT_CLIENT"):
        raise HTTPException(status_code=400, detail="Strategy must be KEEP_SERVER or ACCEPT_CLIENT")
    conflict = db.query(SyncConflict).filter(SyncConflict.id == conflict_id).first()
    if not conflict:
        raise HTTPException(status_code=404, detail="Conflict not found")

    if req.strategy == "ACCEPT_CLIENT":
        data = json.loads(conflict.client_payload)
        pat = db.query(Patient).filter(Patient.id == conflict.entity_id).first()
        if pat:
            pat.full_name = data["full_name"]
            pat.age = data["age"]
            pat.symptoms = data["symptoms"]
            pat.version += 1
            pat.updated_at = datetime.now(timezone.utc)

    conflict.resolution = req.strategy
    db.commit()
    return {"id": conflict.id, "resolution": conflict.resolution}


@app.post("/api/referrals", status_code=201)
def create_referral(req: ReferralCreate, db: Session = Depends(get_db)):
    ref = Referral(
        id=f"ref-{uuid.uuid4().hex[:8]}",
        patient_id=req.patient_id,
        from_clinic_id=req.from_clinic_id,
        to_hospital_id=req.to_hospital_id,
        urgency=req.urgency,
        clinical_summary=req.clinical_summary,
        status="PENDING",
    )
    db.add(ref)
    db.commit()
    return {"id": ref.id, "status": ref.status, "urgency": ref.urgency}


@app.patch("/api/referrals/{ref_id}/status")
def update_referral(ref_id: str, req: ReferralStatusUpdate, db: Session = Depends(get_db)):
    ref = db.query(Referral).filter(Referral.id == ref_id).first()
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found")
    ref.status = req.status
    db.commit()
    return {"id": ref.id, "status": ref.status}


@app.get("/api/medicines")
def list_medicines(db: Session = Depends(get_db)):
    return [
        {"id": m.id, "clinic_id": m.clinic_id, "medicine_name": m.medicine_name, "quantity": m.quantity, "low_stock": m.quantity <= m.reorder_level}
        for m in db.query(MedicineStock).all()
    ]


@app.patch("/api/medicines/{med_id}")
def update_medicine(med_id: str, req: StockUpdate, db: Session = Depends(get_db)):
    med = db.query(MedicineStock).filter(MedicineStock.id == med_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")
    med.quantity = req.quantity
    med.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": med.id, "quantity": med.quantity}


active_rooms: Dict[str, List[WebSocket]] = {}


@app.websocket("/ws/teleconsult/{room_id}")
async def teleconsult_signaling(websocket: WebSocket, room_id: str):
    await websocket.accept()
    peers = active_rooms.setdefault(room_id, [])
    peers.append(websocket)
    redis_client.set(f"teleconsult:room:{room_id}:peers", len(peers), ex=3600)
    try:
        while True:
            msg = await websocket.receive_text()
            for peer in list(peers):
                if peer is not websocket:
                    await peer.send_text(msg)
    except WebSocketDisconnect:
        if websocket in peers:
            peers.remove(websocket)
        redis_client.set(f"teleconsult:room:{room_id}:peers", len(peers), ex=3600)
