"""Artisan Capacity Calendar & Voice-Assisted Availability routes."""

from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import ArtisanCapacity, ArtisanProfile, User
from app.schemas.schemas import CapacityUpdateRequest, VoiceCapacityRequest

router = APIRouter(prefix="/api/capacity", tags=["Capacity Calendar"])


@router.get("/my")
def get_my_capacity(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    rows = (
        db.query(ArtisanCapacity)
        .filter(ArtisanCapacity.artisan_id == artisan.id)
        .order_by(ArtisanCapacity.week_start_date.asc())
        .all()
    )
    return {
        "artisan_id": artisan.id,
        "weekly_baseline_units": artisan.weekly_capacity_units,
        "entries": [
            {
                "id": r.id,
                "week_start_date": r.week_start_date.isoformat(),
                "craft_category": r.craft_category,
                "total_capacity_units": r.total_capacity_units,
                "reserved_units": r.reserved_units,
                "open_units": 0 if r.is_blocked else max(0, r.total_capacity_units - r.reserved_units),
                "is_blocked": r.is_blocked,
                "block_reason": r.block_reason,
                "materials_ready": r.materials_ready,
                "updated_via": r.updated_via,
            }
            for r in rows
        ],
    }


@router.post("/update")
def upsert_capacity(
    req: CapacityUpdateRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")

    row = (
        db.query(ArtisanCapacity)
        .filter(
            ArtisanCapacity.artisan_id == artisan.id,
            ArtisanCapacity.week_start_date == req.week_start_date,
            ArtisanCapacity.craft_category == req.craft_category,
        )
        .first()
    )
    if not row:
        row = ArtisanCapacity(
            artisan_id=artisan.id,
            week_start_date=req.week_start_date,
            craft_category=req.craft_category,
            total_capacity_units=req.total_capacity_units,
            reserved_units=0,
        )
        db.add(row)
    else:
        if req.total_capacity_units < row.reserved_units and not req.is_blocked:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot reduce capacity below already-reserved {row.reserved_units} units.",
            )
        row.total_capacity_units = req.total_capacity_units

    row.is_blocked = req.is_blocked
    row.block_reason = req.block_reason
    row.materials_ready = req.materials_ready
    row.updated_via = req.updated_via
    db.commit()
    return {"id": row.id, "week_start_date": row.week_start_date.isoformat(), "is_blocked": row.is_blocked}


@router.post("/voice-parse")
def parse_voice_capacity(
    req: VoiceCapacityRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    return orchestrator.parse_voice_capacity_command(db, current_user, req.utterance)
