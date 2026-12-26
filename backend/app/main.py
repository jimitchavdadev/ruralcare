import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from .models import Base, Clinic, MedicineStock, Patient, Referral, SessionLocal, SyncConflict, engine
from .routes_sync import get_db, redis_client, router as sync_router
from .schemas import ReferralCreate, ReferralStatusUpdate, StockUpdate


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


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="RuralCare Network API", version="1.0.0", lifespan=lifespan)
app.include_router(sync_router)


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
    patient_ids = {p.id for p in patients}
    referrals = db.query(Referral).filter(
        (Referral.from_clinic_id == clinic_id) | (Referral.to_hospital_id == clinic_id)
    ).all()
    medicines = db.query(MedicineStock).filter(MedicineStock.clinic_id == clinic_id).all()
    low_stock = [m for m in medicines if m.quantity <= m.reorder_level]
    conflicts = [
        c for c in db.query(SyncConflict).filter(SyncConflict.resolution == "UNRESOLVED").all()
        if c.entity_id in patient_ids
    ]
    return {
        "clinic": {"id": clinic.id, "name": clinic.name, "kind": clinic.kind},
        "patientCount": len(patients),
        "pendingReferrals": len([r for r in referrals if r.status == "PENDING"]),
        "lowStockCount": len(low_stock),
        "unresolvedConflicts": len(conflicts),
        "patients": [{"id": p.id, "full_name": p.full_name, "version": p.version, "symptoms": p.symptoms} for p in patients],
        "medicines": [{"id": m.id, "medicine_name": m.medicine_name, "quantity": m.quantity, "reorder_level": m.reorder_level} for m in medicines],
    }


@app.post("/api/referrals", status_code=201)
def create_referral(req: ReferralCreate, db: Session = Depends(get_db)):
    if not db.query(Patient).filter(Patient.id == req.patient_id).first():
        raise HTTPException(status_code=404, detail="Patient not found")
    if not db.query(Clinic).filter(Clinic.id == req.from_clinic_id).first():
        raise HTTPException(status_code=404, detail="Source clinic not found")
    if not db.query(Clinic).filter(Clinic.id == req.to_hospital_id).first():
        raise HTTPException(status_code=404, detail="Target hospital not found")
    ref = Referral(
        id=f"ref-{uuid.uuid4().hex[:8]}",
        patient_id=req.patient_id,
        from_clinic_id=req.from_clinic_id,
        to_hospital_id=req.to_hospital_id,
        urgency=req.urgency,
        clinical_summary=req.clinical_summary.strip(),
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
