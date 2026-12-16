"""Products, Marketplace Discovery, Voice-to-Business, Profit Guardian, Evidence & Craft Passports."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.core.config import get_settings
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    AuditLog,
    CraftPassport,
    Product,
    ProductEvidence,
    ProductImage,
    User,
    VerificationRequest,
)
from app.schemas.schemas import (
    EvidenceCreateRequest,
    ProductCreateRequest,
    ProfitCalcRequest,
    VerificationSubmitRequest,
    VoiceDraftRequest,
)
from app.services.profit_engine import calculate_profit_guardian
from app.services.qr_service import compute_tamper_hash, generate_qr_svg

router = APIRouter(tags=["Products & Passports"])
settings = get_settings()


def _serialize_product(db: Session, p: Product, include_costs: bool = False) -> dict:
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == p.artisan_id).first()
    images = db.query(ProductImage).filter(ProductImage.product_id == p.id).order_by(ProductImage.is_primary.desc(), ProductImage.id).all()
    evidence = db.query(ProductEvidence).filter(ProductEvidence.product_id == p.id).all()
    passport = db.query(CraftPassport).filter(CraftPassport.product_id == p.id).first()

    out = {
        "id": p.id,
        "artisan_id": p.artisan_id,
        "artisan": {
            "id": artisan.id,
            "display_name": artisan.display_name,
            "display_name_ta": artisan.display_name_ta,
            "village": artisan.village,
            "district": artisan.district,
            "state": artisan.state,
            "primary_craft": artisan.primary_craft,
            "verification_status": artisan.verification_status,
            "avatar_url": artisan.avatar_url,
            "weekly_capacity_units": artisan.weekly_capacity_units,
        } if artisan else None,
        "title_en": p.title_en,
        "title_ta": p.title_ta,
        "description_en": p.description_en,
        "description_ta": p.description_ta,
        "category": p.category,
        "craft_technique": p.craft_technique,
        "materials_declared": p.materials_declared,
        "specifications": p.specifications,
        "tags": p.tags,
        "keywords": p.keywords,
        "selling_price": p.selling_price,
        # Cost-derived price band is private to the artisan (it reveals the break-even cost).
        "suggested_min_price": p.suggested_min_price if include_costs else None,
        "suggested_max_price": p.suggested_max_price if include_costs else None,
        "min_order_qty": p.min_order_qty,
        "lead_time_days": p.lead_time_days,
        "is_sample_for_demand": p.is_sample_for_demand,
        "declared_summary": p.declared_summary,
        "ai_observed_summary": p.ai_observed_summary,
        "artisan_approved": p.artisan_approved,
        "status": p.status,
        "is_demo": p.is_demo,
        "images": [{"id": im.id, "image_url": im.image_url, "caption": im.caption, "is_primary": im.is_primary} for im in images],
        "evidence_items": [
            {
                "id": ev.id,
                "claim_key": ev.claim_key,
                "claim_statement": ev.claim_statement,
                "evidence_status": ev.evidence_status,
                "source_role": ev.source_role,
                "confidence_note": ev.confidence_note,
                "verified_at": ev.verified_at.isoformat() if ev.verified_at else None,
            }
            for ev in evidence
        ],
        "passport_code": passport.passport_code if passport else None,
        "qr_svg_path": passport.qr_svg_path if passport else None,
        "created_at": p.created_at.isoformat(),
    }
    if include_costs:
        out["cost_breakdown"] = {
            "material_cost": p.material_cost,
            "labour_cost": p.labour_cost,
            "other_cost": p.other_cost,
            "packaging_cost": p.packaging_cost,
            "shipping_cost": p.shipping_cost,
            "estimated_hours": p.estimated_hours,
        }
    return out


# --- Marketplace Discovery (Public & Buyers) ---
@router.get("/api/marketplace/products")
def list_marketplace_products(
    q: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    verified_only: bool = Query(False),
    demand_samples_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.status == "published", Product.artisan_approved.is_(True))
    if category and category != "All":
        query = query.filter(Product.category == category)
    if demand_samples_only:
        query = query.filter(Product.is_sample_for_demand.is_(True))
    items = query.order_by(Product.created_at.desc()).all()

    results = []
    for p in items:
        ser = _serialize_product(db, p, include_costs=False)
        if verified_only and (not ser["artisan"] or ser["artisan"]["verification_status"] != "verified"):
            continue
        if q:
            hay = f"{p.title_en} {p.title_ta or ''} {p.description_en} {p.category} {p.craft_technique} {' '.join(p.materials_declared or [])}".lower()
            if q.lower() not in hay:
                continue
        results.append(ser)
    return results


@router.get("/api/marketplace/artisans")
def list_public_artisans(
    craft: Optional[str] = Query(None),
    verified_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    q = db.query(ArtisanProfile)
    if verified_only:
        q = q.filter(ArtisanProfile.verification_status == "verified")
    artisans = q.all()
    out = []
    for a in artisans:
        if craft and craft.lower() not in a.primary_craft.lower():
            continue
        pub_count = db.query(Product).filter(Product.artisan_id == a.id, Product.status == "published").count()
        out.append({
            "id": a.id,
            "display_name": a.display_name,
            "display_name_ta": a.display_name_ta,
            "village": a.village,
            "district": a.district,
            "state": a.state,
            "primary_craft": a.primary_craft,
            "craft_skills": a.craft_skills,
            "years_experience": a.years_experience,
            "bio_en": a.bio_en,
            "bio_ta": a.bio_ta,
            "weekly_capacity_units": a.weekly_capacity_units,
            "verification_status": a.verification_status,
            "completed_orders_count": a.completed_orders_count,
            "on_time_completion_rate": a.on_time_completion_rate,
            "avatar_url": a.avatar_url,
            "published_products_count": pub_count,
            "is_demo": a.is_demo,
        })
    return out


# --- Artisan Product Management & Voice-to-Business ---
@router.get("/api/artisan/products")
def list_my_products(
    current_user: User = Depends(require_roles("artisan", "admin")),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        items = db.query(Product).order_by(Product.created_at.desc()).all()
    else:
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        if not artisan:
            return []
        items = db.query(Product).filter(Product.artisan_id == artisan.id).order_by(Product.created_at.desc()).all()
    return [_serialize_product(db, p, include_costs=True) for p in items]


@router.post("/api/ai/voice-to-product")
def generate_voice_draft(
    req: VoiceDraftRequest,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    img_local = None
    if req.image_url and req.image_url.startswith("/uploads/"):
        img_local = str(settings.upload_path / req.image_url.replace("/uploads/", "", 1))
    return orchestrator.voice_to_product_draft(
        db,
        current_user,
        transcript=req.transcript,
        language=req.language,
        material_cost=req.material_cost,
        labour_cost=req.labour_cost,
        other_cost=req.other_cost,
        estimated_hours=req.estimated_hours,
        image_path=img_local,
    )


@router.post("/api/products", status_code=status.HTTP_201_CREATED)
def create_product(
    req: ProductCreateRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")

    profit = calculate_profit_guardian(
        material_cost=req.material_cost,
        labour_cost=req.labour_cost,
        other_cost=req.other_cost,
        packaging_cost=req.packaging_cost,
        shipping_cost=req.shipping_cost,
        offered_price=req.selling_price,
        estimated_hours=req.estimated_hours,
        declared_min_hourly_wage=artisan.declared_min_hourly_wage,
    )

    product = Product(
        artisan_id=artisan.id,
        title_en=req.title_en,
        title_ta=req.title_ta,
        description_en=req.description_en,
        description_ta=req.description_ta,
        category=req.category,
        craft_technique=req.craft_technique,
        materials_declared=req.materials_declared,
        specifications=req.specifications,
        tags=req.tags,
        keywords=req.keywords,
        material_cost=req.material_cost,
        labour_cost=req.labour_cost,
        other_cost=req.other_cost,
        packaging_cost=req.packaging_cost,
        shipping_cost=req.shipping_cost,
        estimated_hours=req.estimated_hours,
        selling_price=req.selling_price,
        suggested_min_price=profit.suggested_min_price,
        suggested_max_price=profit.suggested_max_price,
        min_order_qty=req.min_order_qty,
        lead_time_days=req.lead_time_days,
        is_sample_for_demand=req.is_sample_for_demand,
        voice_transcript=req.voice_transcript,
        declared_summary={
            "materials": req.materials_declared,
            "craft_technique": req.craft_technique,
            "specifications": req.specifications,
            "source": "Artisan Declaration",
        },
        ai_observed_summary={
            "notes": req.ai_observed_notes or ["Awaiting photo upload for visual observation."],
            "source": "AI Visual Observation (Unverified)",
        },
        artisan_approved=req.artisan_approved,
        status="published" if req.artisan_approved else "pending_approval",
    )
    db.add(product)
    db.flush()

    for idx, url in enumerate(req.image_urls):
        db.add(ProductImage(product_id=product.id, image_url=url, is_primary=(idx == 0)))

    # Initial claim-level evidence graph: Declared + AI Observed kept strictly separate
    db.add(
        ProductEvidence(
            product_id=product.id,
            claim_key="craft_technique",
            claim_statement=f"Crafted via {req.craft_technique} in {artisan.village}",
            evidence_status="DECLARED",
            source_role="artisan",
            confidence_note="Self-declared by artisan during listing creation.",
        )
    )
    for mat in req.materials_declared:
        db.add(
            ProductEvidence(
                product_id=product.id,
                claim_key=f"material_{mat.lower().replace(' ', '_')}",
                claim_statement=f"Material declared: {mat}",
                evidence_status="DECLARED",
                source_role="artisan",
                confidence_note="Declared by artisan; not yet independently verified.",
            )
        )
    if req.ai_observed_notes:
        db.add(
            ProductEvidence(
                product_id=product.id,
                claim_key="visual_observation",
                claim_statement="; ".join(req.ai_observed_notes)[:280],
                evidence_status="AI_OBSERVED",
                source_role="gemini_vision",
                confidence_note="Observed from uploaded image only; not a substitute for physical verification.",
            )
        )

    # Automatically create Craft Passport + QR SVG
    passport_code = f"KP-{product.id:04d}-{artisan.village[:3].upper()}"
    public_url = f"{settings.PUBLIC_BASE_URL}/passport/{passport_code}"
    qr_path = generate_qr_svg(public_url, passport_code)
    tamper_hash = compute_tamper_hash({
        "passport_code": passport_code,
        "product_id": product.id,
        "artisan_id": artisan.id,
        "craft_technique": req.craft_technique,
        "materials": req.materials_declared,
    })
    passport = CraftPassport(
        passport_code=passport_code,
        product_id=product.id,
        artisan_id=artisan.id,
        public_story_en=req.description_en,
        public_story_ta=req.description_ta,
        process_timeline=[
            {"step": 1, "stage": "Raw Material Prep", "detail": ", ".join(req.materials_declared) or "Natural raw materials"},
            {"step": 2, "stage": "Artisan Craftsmanship", "detail": req.craft_technique},
            {"step": 3, "stage": "Quality & Finishing", "detail": f"Inspected in {artisan.village}"},
        ],
        tamper_hash=tamper_hash,
        qr_svg_path=qr_path,
    )
    db.add(passport)
    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            action="product_created",
            entity_type="product",
            entity_id=str(product.id),
            details={"passport_code": passport_code, "status": product.status},
        )
    )
    db.commit()
    return _serialize_product(db, product, include_costs=True)


@router.post("/api/products/{product_id}/approve-publish")
def approve_and_publish_product(
    product_id: int,
    current_user: User = Depends(require_roles("artisan", "admin")),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    if current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        if not artisan or product.artisan_id != artisan.id:
            raise HTTPException(status_code=403, detail="Not your product.")

    product.artisan_approved = True
    product.status = "published"
    db.commit()
    return _serialize_product(db, product, include_costs=True)


@router.post("/api/products/{product_id}/evidence")
def add_product_evidence(
    product_id: int,
    req: EvidenceCreateRequest,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    ev = ProductEvidence(
        product_id=product.id,
        claim_key=req.claim_key,
        claim_statement=req.claim_statement,
        evidence_status=req.evidence_status,
        source_role=current_user.role,
        confidence_note=req.confidence_note,
        evidence_file_url=req.evidence_file_url,
    )
    db.add(ev)
    db.commit()
    return {"id": ev.id, "claim_key": ev.claim_key, "evidence_status": ev.evidence_status}


# --- Profit Guardian Deterministic Endpoint ---
@router.post("/api/profit-guardian/calculate")
def profit_guardian_calculate(req: ProfitCalcRequest):
    return calculate_profit_guardian(
        material_cost=req.material_cost,
        labour_cost=req.labour_cost,
        other_cost=req.other_cost,
        packaging_cost=req.packaging_cost,
        shipping_cost=req.shipping_cost,
        platform_fee_pct=req.platform_fee_pct,
        offered_price=req.offered_price,
        quantity=req.quantity,
        estimated_hours=req.estimated_hours,
        declared_min_hourly_wage=req.declared_min_hourly_wage,
    ).to_dict()


# --- Public-Safe Craft Passport + QR Destination (Never exposes PII or private docs) ---
@router.get("/api/passports/public/{passport_code}")
def get_public_craft_passport(passport_code: str, db: Session = Depends(get_db)):
    passport = db.query(CraftPassport).filter(CraftPassport.passport_code == passport_code, CraftPassport.is_public.is_(True)).first()
    if not passport:
        raise HTTPException(status_code=404, detail="Craft Passport not found.")
    product = db.query(Product).filter(Product.id == passport.product_id).first()
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == passport.artisan_id).first()
    images = db.query(ProductImage).filter(ProductImage.product_id == product.id).order_by(ProductImage.is_primary.desc(), ProductImage.id).all() if product else []
    evidence = db.query(ProductEvidence).filter(ProductEvidence.product_id == product.id).all() if product else []

    from app.models.upgrade_models import CraftStory, TrustPassport

    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == passport.artisan_id, TrustPassport.status == "active").first()
    stories = db.query(CraftStory).filter(CraftStory.artisan_id == passport.artisan_id, CraftStory.status == "published").all()
    stories.sort(key=lambda st: st.product_id != passport.product_id)  # stories about this product first
    links = {
        "trust_passport": {"kalai_artisan_id": tp.kalai_artisan_id, "public_path": f"/trust/{tp.kalai_artisan_id}"} if tp else None,
        "craft_stories": [{"id": st.id, "title": st.title, "public_path": f"/stories/{st.id}", "about_this_product": st.product_id == passport.product_id}
                          for st in stories[:5]],
    }
    return {
        "identity_links": links,
        "passport_code": passport.passport_code,
        "tamper_hash": passport.tamper_hash,
        "qr_svg_path": passport.qr_svg_path,
        "public_story_en": passport.public_story_en,
        "public_story_ta": passport.public_story_ta,
        "process_timeline": passport.process_timeline,
        "artisan": {
            "display_name": artisan.display_name,
            "display_name_ta": artisan.display_name_ta,
            "declared_location": f"{artisan.village}, {artisan.district}, {artisan.state}",
            "primary_craft": artisan.primary_craft,
            "verification_status": artisan.verification_status,
            "avatar_url": artisan.avatar_url,
        } if artisan else None,
        "product": {
            "id": product.id,
            "title_en": product.title_en,
            "title_ta": product.title_ta,
            "category": product.category,
            "craft_technique": product.craft_technique,
            "materials_declared": product.materials_declared,
            "declared_summary": product.declared_summary,
            "ai_observed_summary": product.ai_observed_summary,
            "selling_price": product.selling_price,
            "images": [{"image_url": im.image_url, "caption": im.caption} for im in images],
        } if product else None,
        "evidence_graph": [
            {
                "claim_key": ev.claim_key,
                "claim_statement": ev.claim_statement,
                "evidence_status": ev.evidence_status,
                "source_role": ev.source_role,
                "confidence_note": ev.confidence_note,
                "verified_at": ev.verified_at.isoformat() if ev.verified_at else None,
                # Note: private verification documents are strictly omitted on public route
            }
            for ev in evidence
        ],
    }


# --- Artisan Verification Submission ---
@router.post("/api/artisan/verification", status_code=status.HTTP_201_CREATED)
def submit_verification_evidence(
    req: VerificationSubmitRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    vr = VerificationRequest(
        artisan_id=artisan.id,
        document_type=req.document_type,
        document_url=req.document_url,
        notes=req.notes,
        status="pending",
    )
    db.add(vr)
    db.commit()
    return {"id": vr.id, "status": vr.status, "document_type": vr.document_type}


@router.get("/api/artisan/verification")
def list_my_verification_requests(
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        return []
    rows = db.query(VerificationRequest).filter(VerificationRequest.artisan_id == artisan.id).order_by(VerificationRequest.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "document_type": r.document_type,
            "status": r.status,
            "notes": r.notes,
            "reviewer_notes": r.reviewer_notes,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
