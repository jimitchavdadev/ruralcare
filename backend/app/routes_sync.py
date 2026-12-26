import json
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, List

import redis
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from .models import Clinic, Patient, SessionLocal, SyncConflict
from .schemas import ResolveConflictRequest, SyncPushRequest

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6387/0")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

router = APIRouter()
active_rooms: Dict[str, List[WebSocket]] = {}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/api/sync/push")
def sync_push(payload: SyncPushRequest, db: Session = Depends(get_db)):
    synced = []
    conflicts = []
    now = datetime.now(timezone.utc)

    for item in payload.patients:
        if not db.query(Clinic).filter(Clinic.id == item.clinic_id).first():
            raise HTTPException(status_code=404, detail=f"Clinic not found: {item.clinic_id}")
        existing = db.query(Patient).filter(Patient.id == item.id).first()
        if not existing:
            pat = Patient(
                id=item.id,
                clinic_id=item.clinic_id,
                full_name=item.full_name.strip(),
                age=item.age,
                symptoms=item.symptoms.strip(),
                version=1,
                updated_at=now,
            )
            db.add(pat)
            synced.append({"id": pat.id, "version": 1})
        elif existing.version == item.base_version:
            existing.full_name = item.full_name.strip()
            existing.age = item.age
            existing.symptoms = item.symptoms.strip()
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


@router.post("/api/sync/conflicts/{conflict_id}/resolve")
def resolve_conflict(conflict_id: str, req: ResolveConflictRequest, db: Session = Depends(get_db)):
    conflict = db.query(SyncConflict).filter(SyncConflict.id == conflict_id).first()
    if not conflict:
        raise HTTPException(status_code=404, detail="Conflict not found")

    if req.strategy == "ACCEPT_CLIENT":
        data = json.loads(conflict.client_payload)
        pat = db.query(Patient).filter(Patient.id == conflict.entity_id).first()
        if pat:
            pat.full_name = data["full_name"].strip()
            pat.age = data["age"]
            pat.symptoms = data["symptoms"].strip()
            pat.version += 1
            pat.updated_at = datetime.now(timezone.utc)

    conflict.resolution = req.strategy
    db.commit()
    return {"id": conflict.id, "resolution": conflict.resolution}


@router.websocket("/ws/teleconsult/{room_id}")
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
