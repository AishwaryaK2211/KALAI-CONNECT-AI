"""Living Heritage Archive, AI Craft DNA, Granular Consent, Tamil Unicode PDF Magazine, Growth Coach & Schemes."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.core.config import get_settings
from app.core.security import get_current_user, get_optional_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    HeritageInterview,
    HeritagePublication,
    HeritageRecord,
    Product,
    User,
)
from app.schemas.schemas import (
    GrowthCoachRequest,
    HeritageConsentUpdateRequest,
    HeritageInterviewAnswerRequest,
    HeritageInterviewStartRequest,
)
from app.services.pdf_service import generate_heritage_magazine_pdf
from app.services.qr_service import generate_qr_svg

router = APIRouter(tags=["Living Heritage & Coach"])
settings = get_settings()

INTERVIEW_QUESTIONS = [
    {"key": "personal_journey", "en": "How did you first learn this craft, and how many years have you practiced it?", "ta": "இந்தக் கலையை முதலில் எப்படி கற்றுக்கொண்டீர்கள், எத்தனை ஆண்டுகளாகச் செய்து வருகிறீர்கள்?"},
    {"key": "family_lineage", "en": "What is your family or community lineage behind this craft?", "ta": "உங்கள் குடும்பம் அல்லது சமூகத்தின் பாரம்பரியக் கலை வரலாறு என்ன?"},
    {"key": "traditional_techniques", "en": "Walk us through your core traditional steps, motifs, or loom/kiln techniques.", "ta": "உங்கள் பாரம்பரிய செய்முறைகள், வடிவங்கள் மற்றும் கருவிகளை விவரிக்கவும்."},
    {"key": "tools_and_materials", "en": "Which traditional tools and natural materials do you use?", "ta": "நீங்கள் பயன்படுத்தும் பாரம்பரிய கருவிகள் மற்றும் இயற்கை மூலப்பொருட்கள் யாவை?"},
    {"key": "cultural_significance", "en": "Why does this craft carry cultural or regional meaning in your village?", "ta": "உங்கள் ஊரில் இந்தக் கலைக்கு உள்ள கலாச்சார முக்கியத்துவம் என்ன?"},
    {"key": "advice_for_youth", "en": "What message or advice would you share with the next generation of makers?", "ta": "அடுத்த தலைமுறை கலைஞர்களுக்கு நீங்கள் கூற விரும்பும் அறிவுரை என்ன?"},
]


@router.post("/api/heritage/interviews/start", status_code=status.HTTP_201_CREATED)
def start_heritage_interview(
    req: HeritageInterviewStartRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    iv = HeritageInterview(
        artisan_id=artisan.id,
        craft_name=req.craft_name,
        language=req.language,
        current_step=0,
        qa_transcript=[],
        status="in_progress",
    )
    db.add(iv)
    db.commit()
    return {
        "interview_id": iv.id,
        "step": 0,
        "total_steps": len(INTERVIEW_QUESTIONS),
        "next_question": INTERVIEW_QUESTIONS[0],
    }


@router.post("/api/heritage/interviews/{interview_id}/answer")
def answer_heritage_interview(
    interview_id: int,
    req: HeritageInterviewAnswerRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    iv = db.query(HeritageInterview).filter(HeritageInterview.id == interview_id, HeritageInterview.artisan_id == artisan.id).first()
    if not iv:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if iv.status == "completed":
        raise HTTPException(status_code=400, detail="Interview already completed.")

    q_obj = INTERVIEW_QUESTIONS[iv.current_step]
    transcript = list(iv.qa_transcript or [])
    transcript.append({
        "key": q_obj["key"],
        "question_en": q_obj["en"],
        "question_ta": q_obj["ta"],
        "answer": req.answer_text,
        "media_url": req.media_url,
    })
    iv.qa_transcript = transcript
    iv.current_step += 1

    if iv.current_step >= len(INTERVIEW_QUESTIONS):
        iv.status = "completed"
        answers_by_key = {item["key"]: item["answer"] for item in transcript}
        tools = [t.strip() for t in answers_by_key.get("tools_and_materials", "").split(",") if t.strip()]
        record = HeritageRecord(
            artisan_id=artisan.id,
            interview_id=iv.id,
            title_en=f"{artisan.display_name}: Living Memory of {iv.craft_name}",
            title_ta=f"{artisan.display_name_ta or artisan.display_name}: {iv.craft_name} கலை வரலாறு",
            craft_category=iv.craft_name,
            personal_journey=answers_by_key.get("personal_journey"),
            family_lineage=answers_by_key.get("family_lineage"),
            traditional_techniques=answers_by_key.get("traditional_techniques"),
            tools_and_materials=tools,
            cultural_significance=answers_by_key.get("cultural_significance"),
            advice_for_youth=answers_by_key.get("advice_for_youth"),
            craft_dna_recipe={
                "craft": iv.craft_name,
                "tools": tools,
                "steps_summary": answers_by_key.get("traditional_techniques"),
                "recorded_in_language": iv.language,
            },
            source_classification="ORAL_TESTIMONY",
            visibility="private",  # Private until artisan explicitly grants consent!
            artisan_approved=False,
        )
        db.add(record)
        db.commit()
        return {
            "interview_id": iv.id,
            "completed": True,
            "heritage_record_id": record.id,
            "note": "Record created as PRIVATE draft. Review, set consent visibility, and approve before publishing.",
        }

    db.commit()
    return {
        "interview_id": iv.id,
        "completed": False,
        "step": iv.current_step,
        "total_steps": len(INTERVIEW_QUESTIONS),
        "next_question": INTERVIEW_QUESTIONS[iv.current_step],
    }


@router.get("/api/heritage/records")
def list_heritage_records(
    q: str = "",
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    rows = db.query(HeritageRecord).order_by(HeritageRecord.created_at.desc()).all()
    results = []
    for r in rows:
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == r.artisan_id).first()
        is_owner = current_user and artisan and artisan.user_id == current_user.id
        is_admin = current_user and current_user.role == "admin"
        is_coop = current_user and current_user.role == "cooperative"
        is_buyer = current_user and current_user.role == "buyer"

        if not (is_owner or is_admin):
            if not r.artisan_approved or r.moderation_status == "flagged":
                continue
            if r.visibility == "private":
                continue
            if r.visibility == "cooperative_only" and not is_coop:
                continue
            if r.visibility == "buyers_only" and not (is_buyer or is_coop):
                continue

        if q and q.lower() not in f"{r.title_en} {r.craft_category} {r.personal_journey or ''}".lower():
            continue

        # Respect selected_sections granularity when not owner/admin
        show_lineage = is_owner or is_admin or r.visibility != "selected_sections" or ("family_lineage" in (r.public_sections or []))
        show_tech = is_owner or is_admin or r.visibility != "selected_sections" or ("traditional_techniques" in (r.public_sections or []))

        pub = db.query(HeritagePublication).filter(HeritagePublication.heritage_record_id == r.id).first()

        results.append({
            "id": r.id,
            "artisan_id": r.artisan_id,
            "artisan_name": artisan.display_name if artisan else "Artisan",
            "village": artisan.village if artisan else "",
            "title_en": r.title_en,
            "title_ta": r.title_ta,
            "craft_category": r.craft_category,
            "personal_journey": r.personal_journey,
            "family_lineage": r.family_lineage if show_lineage else "[Restricted by Artisan Heritage Consent]",
            "traditional_techniques": r.traditional_techniques if show_tech else "[Restricted by Artisan Heritage Consent]",
            "tools_and_materials": r.tools_and_materials,
            "cultural_significance": r.cultural_significance,
            "advice_for_youth": r.advice_for_youth,
            "craft_dna_recipe": r.craft_dna_recipe if show_tech else {},
            "source_classification": r.source_classification,
            "visibility": r.visibility,
            "public_sections": r.public_sections,
            "artisan_approved": r.artisan_approved,
            "publication": {
                "publication_code": pub.publication_code,
                "pdf_url": pub.pdf_url,
                "qr_svg_path": pub.qr_svg_path,
                "edition_label": pub.edition_label,
            } if pub else None,
            "created_at": r.created_at.isoformat(),
        })
    return results


@router.post("/api/heritage/records/{record_id}/consent")
def update_heritage_consent(
    record_id: int,
    req: HeritageConsentUpdateRequest,
    current_user: User = Depends(require_roles("artisan", "admin")),
    db: Session = Depends(get_db),
):
    r = db.query(HeritageRecord).filter(HeritageRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Heritage record not found.")
    if current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        if not artisan or r.artisan_id != artisan.id:
            raise HTTPException(status_code=403, detail="Only the owning artisan can change heritage consent.")
    r.visibility = req.visibility
    r.public_sections = req.public_sections
    r.artisan_approved = req.artisan_approved
    db.commit()
    return {"id": r.id, "visibility": r.visibility, "artisan_approved": r.artisan_approved}


@router.post("/api/heritage/records/{record_id}/publish-magazine")
def generate_heritage_magazine(
    record_id: int,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    r = db.query(HeritageRecord).filter(HeritageRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Heritage record not found.")
    if not r.artisan_approved:
        raise HTTPException(status_code=400, detail="Artisan must review and approve this heritage record before magazine generation.")

    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == r.artisan_id).first()
    pub_code = f"HMAG-{r.id:03d}-{uuid.uuid4().hex[:4].upper()}"
    pdf_url = generate_heritage_magazine_pdf(
        publication_code=pub_code,
        title=r.title_en,
        title_ta=r.title_ta,
        artisan_name=artisan.display_name if artisan else "Artisan",
        village=f"{artisan.village}, {artisan.district}" if artisan else "Tamil Nadu",
        craft_category=r.craft_category,
        personal_journey=r.personal_journey or "",
        family_lineage=r.family_lineage or "",
        traditional_techniques=r.traditional_techniques or "",
        cultural_significance=r.cultural_significance or "",
        advice_for_youth=r.advice_for_youth or "",
        tools_and_materials=r.tools_and_materials or [],
        source_classification=r.source_classification,
    )
    qr_path = generate_qr_svg(f"{settings.PUBLIC_BASE_URL}/heritage/{pub_code}", pub_code)

    pub = HeritagePublication(
        publication_code=pub_code,
        heritage_record_id=r.id,
        title=r.title_en,
        pdf_url=pdf_url,
        qr_svg_path=qr_path,
        is_public=(r.visibility in ("public", "selected_sections")),
    )
    db.add(pub)
    db.commit()
    return {
        "publication_code": pub.publication_code,
        "pdf_url": pub.pdf_url,
        "qr_svg_path": pub.qr_svg_path,
    }


@router.post("/api/growth-coach/ask")
def ask_growth_coach(
    req: GrowthCoachRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    return orchestrator.growth_coach_reply(db, current_user, artisan, req.question)


@router.get("/api/insights/schemes-and-workshops")
def get_schemes_and_workshops(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Curated Govt Welfare Scheme Advisor (non-PII demo directory) & Skill Workshops."""
    products_count = db.query(Product).filter(Product.status == "published").count()
    return {
        "disclaimer": "Curated reference information only. Verify official eligibility on ministry portals; no real Aadhaar data is linked.",
        "schemes": [
            {
                "name": "PM Vishwakarma Artisan Support",
                "scope": "Central · Traditional Craftspeople",
                "benefit": "Toolkit incentive up to ₹15,000 + collateral-free enterprise credit & skill upgradation",
                "eligibility_hint": "Handloom weavers, potters, woodworkers, embroiderers",
            },
            {
                "name": "Tamil Nadu Handloom Weavers' Savings & Security Scheme",
                "scope": "State · Tamil Nadu",
                "benefit": "Co-operative loom modernization subsidy & pension contribution support",
                "eligibility_hint": "Registered handloom cooperative members in Tamil Nadu",
            },
            {
                "name": "Ambedkar Hastshilp Vikas Yojana (AHVY)",
                "scope": "Central · Ministry of Textiles",
                "benefit": "Cluster formation, raw material bank, and design workshop grants for artisan collectives",
                "eligibility_hint": "Self-help groups & artisan cooperatives (10+ makers)",
            },
        ],
        "workshops": [
            {
                "id": "ws-1",
                "title": "Natural Indigo & Madder Vat Dyeing (Kanchipuram Cluster)",
                "mentor": "Lakshmi · Master Weaver",
                "duration": "18 min video module",
                "tags": ["natural-dye", "handloom", "tamil"],
            },
            {
                "id": "ws-2",
                "title": "Consistent Chain-Stitch Tension for Export Bag Orders",
                "mentor": "Meena · Embroidery Lead",
                "duration": "12 min video module",
                "tags": ["embroidery", "quality-control", "tamil"],
            },
        ],
        "platform_catalog_count": products_count,
    }
