"""KALAI Trust Passport (platform-issued, NOT government-issued), private credential
review, public passport + QR, profile voice introductions, and server speech endpoints."""

import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import check_rate_limit, get_current_user, require_roles
from app.db.session import get_db
from app.models.models import ArtisanProfile, AuditLog, BuyerProfile, Product, User, VerificationRequest
from app.models.upgrade_models import ArtisanAchievement, CraftStory, TrustPassport
from app.services.notification_service import send_notification
from app.services.qr_service import generate_qr_svg
from app.services.speech_service import synthesize_speech, transcribe_audio_bytes

router = APIRouter(tags=["Trust Passport & Voice"])
settings = get_settings()

PLATFORM_DISCLAIMER = (
    "The KALAI Trust Passport is issued by the KALAI CONNECT platform after manual review of documents "
    "the artisan submitted. It is not a government-issued identity document."
)
DOC_TYPES = {"pahchan_card", "other_govt_artisan_id", "cooperative_membership", "workshop_evidence"}
PRIVATE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}


def private_dir() -> Path:
    """Outside the public /uploads mount — only served through authenticated endpoints."""
    p = Path(settings.LOCAL_UPLOAD_DIR).resolve().parent / "private_docs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _mask(id_number: str) -> str:
    s = "".join(ch for ch in id_number if ch.isalnum())
    return ("•" * max(0, len(s) - 4)) + s[-4:] if s else ""


def _artisan_for(user: User, db: Session) -> ArtisanProfile:
    art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    return art


@router.post("/api/trust/credentials", status_code=201)
async def submit_credential(
    document_type: str = Form(...),
    id_number: str = Form(""),
    notes: str = Form(""),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    if document_type not in DOC_TYPES:
        raise HTTPException(status_code=422, detail=f"document_type must be one of {sorted(DOC_TYPES)}.")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in PRIVATE_EXT:
        raise HTTPException(status_code=400, detail="Upload a JPG, PNG, WEBP or PDF document.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB.")
    art = _artisan_for(current_user, db)
    name = f"{uuid.uuid4().hex}{ext}"
    (private_dir() / name).write_bytes(content)
    masked = _mask(id_number)
    vr = VerificationRequest(
        artisan_id=art.id,
        document_type=document_type,
        document_url=f"private://{name}",
        notes=(f"ID ending {masked[-4:]}. " if masked else "") + notes[:500],
        status="pending",
    )
    db.add(vr)
    art.verification_status = "pending"
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="credential_submitted",
                    entity_type="verification_request", details={"document_type": document_type}))
    db.commit()
    return {"id": vr.id, "status": vr.status, "masked_id": masked}


@router.get("/api/trust/me")
def my_trust_status(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan_for(current_user, db)
    reqs = db.query(VerificationRequest).filter(VerificationRequest.artisan_id == art.id).order_by(VerificationRequest.created_at.desc()).all()
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == art.id).first()
    return {
        "verification_status": art.verification_status,
        "submissions": [
            {"id": r.id, "document_type": r.document_type, "status": r.status, "reviewer_notes": r.reviewer_notes,
             "submitted_at": r.created_at.isoformat(), "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None}
            for r in reqs
        ],
        "passport": _passport_dict(tp) if tp else None,
        "disclaimer": PLATFORM_DISCLAIMER,
    }


@router.get("/api/trust/admin/document/{req_id}")
def admin_view_document(req_id: int, current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    vr = db.query(VerificationRequest).filter(VerificationRequest.id == req_id).first()
    if not vr or not vr.document_url.startswith("private://"):
        raise HTTPException(status_code=404, detail="Private document not found.")
    path = (private_dir() / vr.document_url.removeprefix("private://")).resolve()
    if private_dir().resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="Private document not found.")
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="admin", action="credential_document_viewed",
                    entity_type="verification_request", entity_id=str(req_id)))
    db.commit()
    return FileResponse(str(path))


def _passport_dict(tp: TrustPassport) -> dict:
    return {
        "kalai_artisan_id": tp.kalai_artisan_id,
        "status": tp.status,
        "public_url": tp.public_url,
        "qr_svg_url": tp.qr_svg_path,
        "issued_at": tp.issued_at.isoformat(),
    }


def issue_trust_passport(db: Session, artisan: ArtisanProfile, *, issued_by: int, request_id: Optional[int]) -> TrustPassport:
    """Idempotent: re-approval re-activates the existing passport instead of minting a new ID."""
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == artisan.id).first()
    if tp:
        tp.status = "active"
        tp.verification_request_id = request_id or tp.verification_request_id
        return tp
    year = datetime.now(timezone.utc).year
    kid = f"KAL-{year}-{artisan.id:05d}-{secrets.token_hex(2).upper()}"
    url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}/trust/{kid}"
    tp = TrustPassport(
        artisan_id=artisan.id, kalai_artisan_id=kid, verification_request_id=request_id, status="active",
        qr_svg_path=generate_qr_svg(url, f"trust-{kid}"), public_url=url, issued_by_user_id=issued_by,
    )
    db.add(tp)
    db.add(AuditLog(actor_user_id=issued_by, actor_role="admin", action="trust_passport_issued",
                    entity_type="trust_passport", entity_id=kid, details={"artisan_id": artisan.id}))
    send_notification(db, user_id=artisan.user_id, title_en="Your KALAI Trust Passport is issued",
                      body_en=f"Your KALAI Artisan ID is {kid}.", category="verification", link_path=f"/trust/{kid}")
    return tp


def suspend_trust_passport(db: Session, artisan: ArtisanProfile, actor_id: int, status: str) -> None:
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == artisan.id).first()
    if tp and status == "rejected":
        tp.status = "suspended"
        db.add(AuditLog(actor_user_id=actor_id, actor_role="admin", action="trust_passport_suspended",
                        entity_type="trust_passport", entity_id=tp.kalai_artisan_id))


def _approved_achievements(db: Session, artisan_id: int) -> list[ArtisanAchievement]:
    return db.query(ArtisanAchievement).filter(ArtisanAchievement.artisan_id == artisan_id, ArtisanAchievement.status == "approved") \
        .order_by(ArtisanAchievement.year.desc()).all()


def artisan_intro_text(art: ArtisanProfile, tp: Optional[TrustPassport], approved_achievements: Optional[list[str]] = None) -> str:
    """Narration built ONLY from stored, approved profile data — nothing invented."""
    parts = [f"Vanakkam. I am {art.display_name}, a {art.primary_craft} artisan from {art.district}, {art.state}."]
    if art.years_experience:
        parts.append(f"I have {art.years_experience} years of experience in my craft.")
    if art.craft_skills:
        parts.append("My skills include " + ", ".join(str(s) for s in art.craft_skills[:5]) + ".")
    if tp and tp.status == "active":
        parts.append(f"My identity documents were reviewed by KALAI, and my KALAI Artisan ID is {tp.kalai_artisan_id}.")
    else:
        parts.append("My KALAI verification is not yet complete.")
    if approved_achievements:
        parts.append("Achievements reviewed by KALAI: " + "; ".join(approved_achievements[:3]) + ".")
    if art.bio_en:
        parts.append(art.bio_en[:400])
    return " ".join(p for p in parts if p)


@router.get("/api/trust/public/{kalai_id}")
def public_passport(kalai_id: str, db: Session = Depends(get_db)):
    tp = db.query(TrustPassport).filter(TrustPassport.kalai_artisan_id == kalai_id).first()
    if not tp:
        raise HTTPException(status_code=404, detail="Trust Passport not found.")
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == tp.artisan_id).first()
    products = db.query(Product).filter(Product.artisan_id == art.id, Product.status == "published").limit(12).all()
    stories = db.query(CraftStory).filter(CraftStory.artisan_id == art.id, CraftStory.status == "published").limit(6).all()
    achs = _approved_achievements(db, art.id)
    return {
        "passport": _passport_dict(tp),
        "verification": "verified_by_platform_review" if tp.status == "active" else tp.status,
        "artisan": {
            "id": art.id, "display_name": art.display_name, "display_name_ta": art.display_name_ta,
            "primary_craft": art.primary_craft, "craft_skills": art.craft_skills, "years_experience": art.years_experience,
            "district": art.district, "state": art.state,  # village / address deliberately omitted
            "bio_en": art.bio_en, "bio_ta": art.bio_ta, "avatar_url": art.avatar_url,
            "completed_orders_count": art.completed_orders_count,
        },
        "achievements": [{"title": x.title, "description": x.description, "year": x.year} for x in achs],
        "products": [{"id": p.id, "title_en": p.title_en, "category": p.category, "selling_price": p.selling_price} for p in products],
        "stories": [{"id": s.id, "title": s.title} for s in stories],
        "voice_intro_text": artisan_intro_text(art, tp, [x.title for x in achs]),
        "disclaimer": PLATFORM_DISCLAIMER,
    }


@router.get("/api/profiles/artisan/{artisan_id}/intro")
def artisan_intro(artisan_id: int, db: Session = Depends(get_db)):
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == artisan_id).first()
    if not art:
        raise HTTPException(status_code=404, detail="Artisan not found.")
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == art.id).first()
    return {"text": artisan_intro_text(art, tp, [x.title for x in _approved_achievements(db, art.id)])}


@router.get("/api/profiles/buyer/{buyer_id}/intro")
def buyer_intro(buyer_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(BuyerProfile).filter(BuyerProfile.id == buyer_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Buyer not found.")
    text = f"{b.organization_name} is a {b.buyer_type} buyer based in {b.city}, {b.state}."
    text += " GST details have been verified." if b.gst_verified else " GST verification is pending."
    if b.repeat_orders_count:
        text += f" They have placed {b.repeat_orders_count} repeat orders on KALAI."
    return {"text": text}


@router.post("/api/speech/transcribe")
async def speech_transcribe(
    file: UploadFile = File(...),
    language: str = Form("ta"),
    current_user: User = Depends(get_current_user),
):
    check_rate_limit(f"stt:{current_user.id}", max_requests=20, window_seconds=60)
    audio = await file.read()
    if not audio:
        raise HTTPException(status_code=400, detail="Empty audio file.")
    if len(audio) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio exceeds Groq's 25 MB limit.")
    return transcribe_audio_bytes(audio_bytes=audio, mime_type=file.content_type or "audio/webm", language_hint=language)


@router.post("/api/speech/tts")
def speech_tts(body: dict, current_user: User = Depends(get_current_user)):
    check_rate_limit(f"tts:{current_user.id}", max_requests=10, window_seconds=60)
    audio, tel = synthesize_speech(str(body.get("text", "")))
    if audio is None:
        # Honest signal for the client to fall back to browser speech synthesis.
        raise HTTPException(status_code=503, detail=tel.get("note") or "TTS unavailable")
    return Response(content=audio, media_type="audio/mpeg")


# ----------------------------- Achievements (artisan-declared, admin-approved) -----------------------------
@router.post("/api/trust/achievements", status_code=201)
async def submit_achievement(
    title: str = Form(..., min_length=3, max_length=200),
    description: str = Form(""),
    year: Optional[int] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    art = _artisan_for(current_user, db)
    if year is not None and not (1950 <= year <= datetime.now(timezone.utc).year):
        raise HTTPException(status_code=422, detail="Year is out of range.")
    ref = None
    if file is not None and file.filename:
        ext = Path(file.filename).suffix.lower()
        if ext not in PRIVATE_EXT:
            raise HTTPException(status_code=400, detail="Evidence must be JPG, PNG, WEBP or PDF.")
        content = await file.read()
        if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Evidence file too large.")
        name = f"{uuid.uuid4().hex}{ext}"
        (private_dir() / name).write_bytes(content)
        ref = f"private://{name}"
    a = ArtisanAchievement(artisan_id=art.id, title=title.strip(), description=description[:1000] or None, year=year, evidence_ref=ref)
    db.add(a)
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="achievement_submitted",
                    entity_type="artisan_achievement", details={"title": title[:200]}))
    db.commit()
    return {"id": a.id, "status": a.status}


@router.get("/api/trust/achievements/mine")
def my_achievements(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan_for(current_user, db)
    return [{"id": a.id, "title": a.title, "year": a.year, "status": a.status, "reviewer_notes": a.reviewer_notes}
            for a in db.query(ArtisanAchievement).filter(ArtisanAchievement.artisan_id == art.id).order_by(ArtisanAchievement.id.desc()).all()]


@router.get("/api/admin/achievements")
def admin_achievements(status: str = "pending", current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    out = []
    for a in db.query(ArtisanAchievement).filter(ArtisanAchievement.status == status).order_by(ArtisanAchievement.id).all():
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
        out.append({"id": a.id, "artisan_name": art.display_name if art else "", "title": a.title, "description": a.description,
                    "year": a.year, "has_evidence": bool(a.evidence_ref), "evidence_path": f"/api/admin/achievements/{a.id}/evidence" if a.evidence_ref else None,
                    "status": a.status})
    return out


@router.get("/api/admin/achievements/{ach_id}/evidence")
def admin_achievement_evidence(ach_id: int, current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    a = db.query(ArtisanAchievement).filter(ArtisanAchievement.id == ach_id).first()
    if not a or not a.evidence_ref:
        raise HTTPException(status_code=404, detail="No evidence file.")
    path = (private_dir() / a.evidence_ref.removeprefix("private://")).resolve()
    if private_dir().resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="No evidence file.")
    return FileResponse(str(path))


class _AchDecision(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    reviewer_notes: str = ""


@router.post("/api/admin/achievements/{ach_id}/decide")
def admin_decide_achievement(ach_id: int, body: _AchDecision, current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    a = db.query(ArtisanAchievement).filter(ArtisanAchievement.id == ach_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Achievement not found.")
    a.status, a.reviewer_notes = body.status, body.reviewer_notes
    a.reviewed_by_user_id, a.reviewed_at = current_user.id, datetime.now(timezone.utc)
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
    if art:
        send_notification(db, user_id=art.user_id, title_en=f"Achievement {body.status}: {a.title}",
                          body_en=body.reviewer_notes or f"Your achievement was {body.status}.", category="verification")
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="admin", action=f"achievement_{body.status}",
                    entity_type="artisan_achievement", entity_id=str(a.id)))
    db.commit()
    return {"id": a.id, "status": a.status}
