from typing import List, Literal
from pydantic import BaseModel, Field


class PatientSyncItem(BaseModel):
    id: str = Field(min_length=3, max_length=64)
    clinic_id: str = Field(min_length=2, max_length=64)
    full_name: str = Field(min_length=2, max_length=120)
    age: int = Field(ge=0, le=130)
    symptoms: str = Field(min_length=1, max_length=1000)
    base_version: int = Field(default=0, ge=0)


class SyncPushRequest(BaseModel):
    patients: List[PatientSyncItem] = Field(default_factory=list, max_length=100)


class ResolveConflictRequest(BaseModel):
    strategy: Literal["KEEP_SERVER", "ACCEPT_CLIENT"]


class ReferralCreate(BaseModel):
    patient_id: str = Field(min_length=3, max_length=64)
    from_clinic_id: str = Field(min_length=2, max_length=64)
    to_hospital_id: str = Field(min_length=2, max_length=64)
    urgency: Literal["EMERGENCY", "URGENT", "ROUTINE"]
    clinical_summary: str = Field(min_length=3, max_length=1000)


class ReferralStatusUpdate(BaseModel):
    status: Literal["PENDING", "ACCEPTED", "COMPLETED", "REJECTED"]


class StockUpdate(BaseModel):
    quantity: int = Field(ge=0, le=1000000)
