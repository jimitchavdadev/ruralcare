import os
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://ruralcare:ruralcare_dev_secret@localhost:5507/ruralcare")
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Clinic(Base):
    __tablename__ = "clinics"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)  # RURAL_CLINIC, DISTRICT_HOSPITAL
    region = Column(String, nullable=False)


class Patient(Base):
    __tablename__ = "patients"
    id = Column(String, primary_key=True)  # client-generated UUID for offline-first
    clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False)
    full_name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    symptoms = Column(Text, nullable=False)
    version = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Referral(Base):
    __tablename__ = "referrals"
    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    from_clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False)
    to_hospital_id = Column(String, ForeignKey("clinics.id"), nullable=False)
    urgency = Column(String, nullable=False)  # EMERGENCY, URGENT, ROUTINE
    clinical_summary = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="PENDING")  # PENDING, ACCEPTED, COMPLETED
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class MedicineStock(Base):
    __tablename__ = "medicine_stock"
    id = Column(String, primary_key=True)
    clinic_id = Column(String, ForeignKey("clinics.id"), nullable=False)
    medicine_name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    reorder_level = Column(Integer, nullable=False, default=20)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class SyncConflict(Base):
    __tablename__ = "sync_conflicts"
    id = Column(String, primary_key=True)
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    server_version = Column(Integer, nullable=False)
    client_base_version = Column(Integer, nullable=False)
    client_payload = Column(Text, nullable=False)
    resolution = Column(String, nullable=False, default="UNRESOLVED")  # UNRESOLVED, KEEP_SERVER, ACCEPT_CLIENT
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
