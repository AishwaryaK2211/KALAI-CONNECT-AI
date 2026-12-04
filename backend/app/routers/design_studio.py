"""Custom Design Studio / Craft Brief Translator routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.core.config import get_settings
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import ArtisanProfile, BuyerProfile, DesignVersion, User
from app.schemas.schemas import DesignBriefRequest, DesignReviewRequest
from app.services.notification_service import send_notification

router = APIRouter(prefix="/api/design-studio", tags=["Custom Design Studio"])
settings = get_settings()


@router.post("/translate-brief", status_code=status.HTTP_201_CREATED)
def create_and_translate_brief(
    req: DesignBriefRequest,
    current_user: User = Depends(require_roles("buyer", "artisan", "cooperative")),
    db: Session = Depends(get_db),
):
    img_local = None
    if req.reference_image_url and req.reference_image_url.startswith("/uploads/"):
        img_local = str(settings.upload_path / req.reference_image_url.replace("/uploads/", "", 1))

    res = orchestrator.translate_design_moodboard(
        db, current_user, mood_notes=req.buyer_mood_notes, image_path=img_local
    )
    buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
    if not buyer:
        buyer = db.query(BuyerProfile).first()

    dv = DesignVersion(
        bulk_requirement_id=req.bulk_requirement_id,
        buyer_id=buyer.id if buyer else 1,
        artisan_id=req.artisan_id,
        version_number=1,
        reference_image_url=req.reference_image_url,
        buyer_mood_notes=req.buyer_mood_notes,
        ai_draft_brief=res["ai_draft_brief"],
        tamil_summary=res["ai_draft_brief"].get("tamil_summary"),
        annotations=[],
        artisan_review_status="ai_draft_pending_review",
        buyer_approved=(current_user.role == "buyer"),
    )
    db.add(dv)
    if req.artisan_id:
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == req.artisan_id).first()
        if art:
            send_notification(
                db,
                user_id=art.user_id,
                title_en="New AI Draft Craft Brief for Your Review",
                title_ta="உங்கள் மதிப்பாய்வுக்கான புதிய வடிவமைப்பு வரைவு",
                body_en="A buyer submitted a custom craft brief. Review feasibility before accepting.",
                category="design_brief",
                link_path="/artisan/overview",
            )
    db.commit()
    return {
        "id": dv.id,
        "artisan_review_status": dv.artisan_review_status,
        "ai_draft_brief": dv.ai_draft_brief,
        "disclaimer": res["disclaimer"],
        "ai_telemetry": res["ai_telemetry"],
    }


@router.get("/briefs")
def list_design_briefs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(DesignVersion).order_by(DesignVersion.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "bulk_requirement_id": d.bulk_requirement_id,
            "buyer_id": d.buyer_id,
            "artisan_id": d.artisan_id,
            "version_number": d.version_number,
            "reference_image_url": d.reference_image_url,
            "buyer_mood_notes": d.buyer_mood_notes,
            "ai_draft_brief": d.ai_draft_brief,
            "tamil_summary": d.tamil_summary,
            "annotations": d.annotations,
            "artisan_review_status": d.artisan_review_status,
            "buyer_approved": d.buyer_approved,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


@router.post("/briefs/{brief_id}/artisan-review")
def artisan_review_brief(
    brief_id: int,
    req: DesignReviewRequest,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    dv = db.query(DesignVersion).filter(DesignVersion.id == brief_id).first()
    if not dv:
        raise HTTPException(status_code=404, detail="Design brief not found.")
    dv.artisan_review_status = req.status
    if req.note:
        dv.annotations = (dv.annotations or []) + [{"by": current_user.full_name, "note": req.note}]
    db.commit()
    return {"id": dv.id, "artisan_review_status": dv.artisan_review_status, "annotations": dv.annotations}
