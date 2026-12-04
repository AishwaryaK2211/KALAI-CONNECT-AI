"""Cooperative / Collective Studio routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    CollaborationRequest,
    CooperativeMember,
    CooperativeProfile,
    Order,
    OrderAllocation,
    User,
)
from app.services.delay_engine import evaluate_delay_warnings

router = APIRouter(prefix="/api/cooperative", tags=["Cooperative Studio"])


@router.get("/overview")
def cooperative_overview(
    current_user: User = Depends(require_roles("cooperative", "admin")),
    db: Session = Depends(get_db),
):
    coop = db.query(CooperativeProfile).filter(CooperativeProfile.user_id == current_user.id).first()
    if not coop:
        coop = db.query(CooperativeProfile).first()
    if not coop:
        return {"cooperative": None, "members": [], "total_weekly_capacity": 0}

    member_links = db.query(CooperativeMember).filter(CooperativeMember.cooperative_id == coop.id).all()
    members = []
    total_cap = 0
    for ml in member_links:
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == ml.artisan_id).first()
        if art:
            if ml.status == "active":
                total_cap += art.weekly_capacity_units
            members.append({
                "membership_id": ml.id,
                "artisan_id": art.id,
                "display_name": art.display_name,
                "village": art.village,
                "district": art.district,
                "primary_craft": art.primary_craft,
                "weekly_capacity_units": art.weekly_capacity_units,
                "verification_status": art.verification_status,
                "membership_status": ml.status,
                "role_in_coop": ml.role_in_coop,
            })

    orders = db.query(Order).all()
    delay_alerts = []
    for o in orders:
        delay_alerts.extend(evaluate_delay_warnings(db, o))

    collabs = db.query(CollaborationRequest).filter(CollaborationRequest.cooperative_id == coop.id).all()

    return {
        "cooperative": {
            "id": coop.id,
            "name": coop.name,
            "name_ta": coop.name_ta,
            "cluster_region": coop.cluster_region,
            "focus_crafts": coop.focus_crafts,
            "registration_code": coop.registration_code,
            "description": coop.description,
            "verification_status": coop.verification_status,
        },
        "members": members,
        "total_weekly_capacity": total_cap,
        "delay_alerts": delay_alerts,
        "collaboration_requests": [
            {
                "id": c.id,
                "title": c.title,
                "summary": c.summary,
                "target_quantity": c.target_quantity,
                "status": c.status,
            }
            for c in collabs
        ],
    }


@router.post("/members/invite")
def invite_artisan_member(
    body: dict,
    current_user: User = Depends(require_roles("cooperative", "admin")),
    db: Session = Depends(get_db),
):
    coop = db.query(CooperativeProfile).filter(CooperativeProfile.user_id == current_user.id).first() or db.query(CooperativeProfile).first()
    artisan_id = body.get("artisan_id")
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == artisan_id).first()
    if not coop or not art:
        raise HTTPException(status_code=404, detail="Cooperative or artisan not found.")
    existing = db.query(CooperativeMember).filter(CooperativeMember.cooperative_id == coop.id, CooperativeMember.artisan_id == art.id).first()
    if existing:
        existing.status = "active"
    else:
        db.add(CooperativeMember(cooperative_id=coop.id, artisan_id=art.id, status="active"))
    db.commit()
    return {"status": "active", "artisan_id": art.id}
