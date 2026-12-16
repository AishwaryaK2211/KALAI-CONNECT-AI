"""Protected Admin Workspace: Verification Queue, Evidence Review, Analytics, Moderation & Audit Logs."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    AuditLog,
    BulkRequirement,
    BuyerEnquiry,
    BuyerProfile,
    CooperativeProfile,
    Dispute,
    HeritageRecord,
    Order,
    Product,
    ProductEvidence,
    User,
    VerificationRequest,
)
from app.schemas.schemas import AdminVerificationDecisionRequest
from app.services.notification_service import send_notification

router = APIRouter(prefix="/api/admin", tags=["Admin Workspace"])
settings = get_settings()


@router.get("/analytics")
def admin_analytics(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    total_artisans = db.query(ArtisanProfile).count()
    verified_artisans = db.query(ArtisanProfile).filter(ArtisanProfile.verification_status == "verified").count()
    total_buyers = db.query(BuyerProfile).count()
    total_coops = db.query(CooperativeProfile).count()
    total_products = db.query(Product).count()
    total_enquiries = db.query(BuyerEnquiry).count()
    total_orders = db.query(Order).count()
    completed_orders = db.query(Order).filter(Order.status == "completed").count()
    total_collabs = db.query(BulkRequirement).count()
    open_disputes = db.query(Dispute).filter(Dispute.status == "open").count()
    demo_records = db.query(User).filter(User.is_demo.is_(True)).count()

    # Craft category distribution from real DB products
    cat_rows = db.query(Product.category, func.count(Product.id)).group_by(Product.category).all()
    order_status_rows = db.query(Order.status, func.count(Order.id)).group_by(Order.status).all()

    return {
        "metrics": {
            "registered_artisans": total_artisans,
            "verified_artisans": verified_artisans,
            "buyers": total_buyers,
            "cooperatives": total_coops,
            "products": total_products,
            "enquiries": total_enquiries,
            "confirmed_orders": total_orders,
            "completed_orders": completed_orders,
            "collaborations": total_collabs,
            "open_disputes": open_disputes,
        },
        "demo_data_notice": f"Includes {demo_records} clearly labelled seeded demonstration user accounts.",
        "charts": {
            "craft_distribution": [{"category": c, "count": n} for c, n in cat_rows],
            "order_status_distribution": [{"status": s, "count": n} for s, n in order_status_rows],
        },
        "integrations": settings.integration_status(),
    }


@router.get("/verification-queue")
def list_verification_queue(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = db.query(VerificationRequest).order_by(VerificationRequest.created_at.desc()).all()
    out = []
    for r in rows:
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == r.artisan_id).first()
        out.append({
            "id": r.id,
            "artisan_id": r.artisan_id,
            "artisan_name": art.display_name if art else "Unknown",
            "village": art.village if art else "",
            "primary_craft": art.primary_craft if art else "",
            "document_type": r.document_type,
            "document_url": r.document_url,  # Exposed ONLY to authenticated admin!
            "document_view_path": f"/api/trust/admin/document/{r.id}" if r.document_url.startswith("private://") else r.document_url,
            "notes": r.notes,
            "status": r.status,
            "reviewer_notes": r.reviewer_notes,
            "created_at": r.created_at.isoformat(),
        })
    return out


@router.post("/verification-queue/{req_id}/decide")
def decide_verification(
    req_id: int,
    body: AdminVerificationDecisionRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    vr = db.query(VerificationRequest).filter(VerificationRequest.id == req_id).first()
    if not vr:
        raise HTTPException(status_code=404, detail="Verification request not found.")
    vr.status = body.status
    vr.reviewer_notes = body.reviewer_notes
    vr.reviewed_by_user_id = current_user.id
    vr.reviewed_at = datetime.now(timezone.utc)

    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == vr.artisan_id).first()
    if art:
        from app.routers.trust_passport import issue_trust_passport, suspend_trust_passport

        if body.status == "approved":
            art.verification_status = "verified"
            issue_trust_passport(db, art, issued_by=current_user.id, request_id=vr.id)
        elif body.status == "rejected":
            art.verification_status = "rejected"
            suspend_trust_passport(db, art, current_user.id, "rejected")
        else:
            art.verification_status = "needs_info"
        send_notification(
            db,
            user_id=art.user_id,
            title_en=f"Seller Verification {body.status.upper()}",
            body_en=body.reviewer_notes or f"Your verification status is now {art.verification_status}.",
            category="verification",
            link_path="/artisan/verification",
        )

    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role="admin",
            action=f"verification_{body.status}",
            entity_type="verification_request",
            entity_id=str(vr.id),
            details={"artisan_id": vr.artisan_id, "notes": body.reviewer_notes},
        )
    )
    db.commit()
    return {"id": vr.id, "status": vr.status}


@router.post("/evidence/{evidence_id}/verify")
def verify_product_evidence(
    evidence_id: int,
    body: dict,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    ev = db.query(ProductEvidence).filter(ProductEvidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence item not found.")
    ev.evidence_status = body.get("evidence_status", "HUMAN_VERIFIED")
    ev.verified_by_user_id = current_user.id
    ev.verified_at = datetime.now(timezone.utc)
    ev.confidence_note = body.get("confidence_note", ev.confidence_note)
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role="admin",
            action="evidence_verified",
            entity_type="product_evidence",
            entity_id=str(ev.id),
            details={"status": ev.evidence_status},
        )
    )
    db.commit()
    return {"id": ev.id, "evidence_status": ev.evidence_status}


@router.get("/users")
def list_all_users(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "preferred_language": u.preferred_language,
            "is_active": u.is_active,
            "is_demo": u.is_demo,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.get("/disputes")
def list_disputes(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = db.query(Dispute).order_by(Dispute.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "order_id": d.order_id,
            "reason": d.reason,
            "details": d.details,
            "status": d.status,
            "resolution_notes": d.resolution_notes,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


@router.post("/disputes/{dispute_id}/resolve")
def resolve_dispute(
    dispute_id: int,
    body: dict,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    d = db.query(Dispute).filter(Dispute.id == dispute_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Dispute not found.")
    d.status = body.get("status", "resolved")
    d.resolution_notes = body.get("resolution_notes", "")
    d.resolved_by_user_id = current_user.id
    db.commit()
    return {"id": d.id, "status": d.status}


@router.get("/audit-logs")
def list_audit_logs(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": a.id,
            "actor_user_id": a.actor_user_id,
            "actor_role": a.actor_role,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "details": a.details,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/products/{product_id}/moderate")
def moderate_product(
    product_id: int,
    body: dict,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found.")
    p.status = body.get("status", "published")
    db.commit()
    return {"id": p.id, "status": p.status}


@router.post("/heritage/{record_id}/moderate")
def moderate_heritage(
    record_id: int,
    body: dict,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    h = db.query(HeritageRecord).filter(HeritageRecord.id == record_id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Heritage record not found.")
    h.moderation_status = body.get("moderation_status", "approved")
    db.commit()
    return {"id": h.id, "moderation_status": h.moderation_status}
