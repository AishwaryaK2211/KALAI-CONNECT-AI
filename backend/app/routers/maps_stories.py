"""Opt-in interactive maps (privacy-preserving) and Digital Craft Storytelling."""

from datetime import datetime, timezone
from math import asin, cos, radians, sin, sqrt
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import check_rate_limit, get_current_user, require_roles
from app.db.session import get_db
from app.models.models import ArtisanProfile, AuditLog, BulkRequirement, BuyerProfile, Product, User
from app.models.upgrade_models import CraftStory, TrustPassport, UserLocation
from app.services.ai_run_log import log_ai_run
from app.services.gemini_service import gemini_adapter

router = APIRouter(tags=["Maps & Craft Stories"])
settings = get_settings()


def _km(a_lat, a_lng, b_lat, b_lng) -> float:
    dlat, dlng = radians(b_lat - a_lat), radians(b_lng - a_lng)
    h = sin(dlat / 2) ** 2 + cos(radians(a_lat)) * cos(radians(b_lat)) * sin(dlng / 2) ** 2
    return 6371 * 2 * asin(sqrt(h))


def _public_coords(loc: UserLocation) -> tuple[float, float]:
    # "area" visibility: rounded to 2 decimals (~1 km) so a home is never pinpointed.
    if loc.visibility == "precise":
        return loc.latitude, loc.longitude
    return round(loc.latitude, 2), round(loc.longitude, 2)


class LocationIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    area_label: str = Field(default="", max_length=200)
    visibility: str = Field(default="area", pattern="^(hidden|area|precise)$")
    business_categories: list[str] = Field(default_factory=list)


@router.put("/api/map/me")
def set_my_location(body: LocationIn, current_user: User = Depends(require_roles("artisan", "buyer")), db: Session = Depends(get_db)):
    loc = db.query(UserLocation).filter(UserLocation.user_id == current_user.id).first() or UserLocation(user_id=current_user.id)
    for k, v in body.model_dump().items():
        setattr(loc, k, v if k != "business_categories" else [c.strip()[:60] for c in v if c.strip()][:12])
    db.add(loc)
    db.add(AuditLog(actor_user_id=current_user.id, actor_role=current_user.role, action="map_visibility_updated",
                    entity_type="user_location", details={"visibility": body.visibility}))
    db.commit()
    return {"saved": True, "visibility": loc.visibility}


@router.get("/api/map/me")
def get_my_location(current_user: User = Depends(require_roles("artisan", "buyer")), db: Session = Depends(get_db)):
    loc = db.query(UserLocation).filter(UserLocation.user_id == current_user.id).first()
    if not loc:
        return {"opted_in": False}
    return {"opted_in": loc.visibility != "hidden", "latitude": loc.latitude, "longitude": loc.longitude, "area_label": loc.area_label,
            "visibility": loc.visibility, "business_categories": loc.business_categories}


@router.get("/api/map/artisans")
def map_artisans(craft: Optional[str] = None, category: Optional[str] = None, verified_only: bool = False,
                 lat: Optional[float] = None, lng: Optional[float] = None, radius_km: float = 500, db: Session = Depends(get_db)):
    out = []
    rows = db.query(UserLocation, User).join(User, User.id == UserLocation.user_id).filter(
        UserLocation.visibility != "hidden", User.role == "artisan", User.is_active.is_(True)).all()
    for loc, user in rows:
        art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
        if not art:
            continue
        if craft and craft.lower() not in f"{art.primary_craft} {' '.join(map(str, art.craft_skills or []))}".lower():
            continue
        if verified_only and art.verification_status != "verified":
            continue
        prods = db.query(Product).filter(Product.artisan_id == art.id, Product.status == "published").all()
        if category and not any(category.lower() in (p.category or "").lower() for p in prods):
            continue
        plat, plng = _public_coords(loc)
        dist = round(_km(lat, lng, plat, plng), 1) if lat is not None and lng is not None else None
        if dist is not None and dist > radius_km:
            continue
        tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == art.id, TrustPassport.status == "active").first()
        out.append({
            "artisan_id": art.id, "name": art.display_name, "craft": art.primary_craft, "district": art.district,
            "area_label": loc.area_label, "lat": plat, "lng": plng, "location_precision": loc.visibility, "distance_km": dist,
            "verification_status": art.verification_status, "kalai_artisan_id": tp.kalai_artisan_id if tp else None,
            "years_experience": art.years_experience,
            "products": [{"id": p.id, "title": p.title_en, "category": p.category, "price": p.selling_price} for p in prods[:5]],
            "stories": [{"id": s.id, "title": s.title} for s in
                        db.query(CraftStory).filter(CraftStory.artisan_id == art.id, CraftStory.status == "published").limit(3).all()],
        })
    return sorted(out, key=lambda r: (r["distance_km"] is None, r["distance_km"] or 0))


@router.get("/api/map/buyers")
def map_buyers(category: Optional[str] = None, lat: Optional[float] = None, lng: Optional[float] = None, radius_km: float = 300,
               current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    """Only business buyers who opted in. Shows business categories + their own OPEN requirements; no contact details."""
    out = []
    rows = db.query(UserLocation, User).join(User, User.id == UserLocation.user_id).filter(
        UserLocation.visibility != "hidden", User.role == "buyer", User.is_active.is_(True)).all()
    for loc, user in rows:
        bp = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
        if not bp or bp.buyer_type == "individual":
            continue
        cats = loc.business_categories or []
        if category and not any(category.lower() in c.lower() for c in cats):
            continue
        plat, plng = _public_coords(loc)
        dist = round(_km(lat, lng, plat, plng), 1) if lat is not None and lng is not None else None
        if dist is not None and dist > radius_km:
            continue
        reqs = db.query(BulkRequirement).filter(BulkRequirement.buyer_id == bp.id, BulkRequirement.status == "open").limit(5).all()
        out.append({
            "buyer_id": bp.id, "organization": bp.organization_name, "buyer_type": bp.buyer_type, "city": bp.city,
            "area_label": loc.area_label, "lat": plat, "lng": plng, "distance_km": dist, "business_categories": cats,
            "gst_verified": bp.gst_verified,
            "open_requirements": [{"id": r.id, "title": r.title, "category": r.craft_category, "quantity": r.quantity,
                                   "deadline": r.target_deadline.isoformat()} for r in reqs],
        })
    return sorted(out, key=lambda r: (r["distance_km"] is None, r["distance_km"] or 0))


@router.get("/api/map/geocode")
def geocode(q: str, current_user: User = Depends(get_current_user)):
    """Server-side LocationIQ forward geocoding (keeps lookups rate-limited per user)."""
    check_rate_limit(f"geocode:{current_user.id}", max_requests=15, window_seconds=60)
    if not settings.MAPS_PUBLIC_KEY:
        raise HTTPException(status_code=503, detail="MAPS_PUBLIC_KEY not configured.")
    try:
        r = httpx.get("https://us1.locationiq.com/v1/search", params={"key": settings.MAPS_PUBLIC_KEY, "q": q[:200], "format": "json",
                      "limit": 5, "countrycodes": "in"}, timeout=15.0)
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Map search service unreachable.")
    if r.status_code == 404:
        return []
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Map search failed ({r.status_code}).")
    return [{"label": x.get("display_name"), "lat": float(x["lat"]), "lng": float(x["lon"])} for x in r.json()]


# ----------------------------- Craft Stories -----------------------------
class _StoryDraft(BaseModel):
    title: str
    introduction: str
    journey: str
    making_process: str
    cultural_heritage: str
    media_captions: list[str] = Field(default_factory=list)


class StoryDraftIn(BaseModel):
    transcript: str = Field(min_length=20, max_length=12000)
    language: str = "ta"
    product_id: Optional[int] = None
    narration_audio_url: Optional[str] = None
    media: list[dict] = Field(default_factory=list)  # [{url, kind: image|video, caption?}] from /api/uploads


def _my_artisan(user: User, db: Session) -> ArtisanProfile:
    a = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    return a


@router.post("/api/stories/draft", status_code=201)
def story_draft(body: StoryDraftIn, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _my_artisan(current_user, db)
    if body.product_id and not db.query(Product).filter(Product.id == body.product_id, Product.artisan_id == art.id).first():
        raise HTTPException(status_code=404, detail="Product not found.")
    media = [m for m in body.media if str(m.get("url", "")).startswith("/uploads/")][:20]
    validated, tel = gemini_adapter.generate_validated(
        schema=_StoryDraft,
        system_instruction=(
            "You turn an artisan's own spoken words into a well-structured craft story. Use ONLY facts stated in the TRANSCRIPT. "
            "Never add achievements, awards, dates, family history, places or production claims that the artisan did not say. "
            "If a section has no information in the transcript, write an empty string for it. Write in English; keep the artisan's voice. "
            "Return JSON: title, introduction, journey, making_process, cultural_heritage, media_captions (one short caption per media item)."
        ),
        user_prompt=f"Artisan: {art.display_name}, craft: {art.primary_craft}, district: {art.district}.\n"
                    f"Media items: {[m.get('kind', 'image') for m in media]}\nTRANSCRIPT (language {body.language}):\n{body.transcript}",
    )
    if validated:
        d = validated.model_dump()
        for m, cap in zip(media, d.pop("media_captions", [])):
            m.setdefault("caption", cap)
        sections, title, provider = d, d.pop("title"), "google_gemini"
    else:
        sections = {"introduction": "", "journey": body.transcript, "making_process": "", "cultural_heritage": ""}
        title, provider = f"{art.primary_craft} — in {art.display_name}'s words", "manual_fallback"
    story = CraftStory(artisan_id=art.id, product_id=body.product_id, language=body.language, source_transcript=body.transcript,
                       narration_audio_url=body.narration_audio_url, title=title[:220], sections=sections, media=media, status="draft")
    db.add(story)
    log_ai_run(db, current_user, "storytelling_agent", tel, input_summary={"language": body.language, "media": len(media)},
               output_summary={"provider": provider}, approval_required=True)
    db.commit()
    return {"id": story.id, "status": story.status, "title": story.title, "sections": story.sections, "media": story.media,
            "provider": provider, "ai_unavailable_reason": None if validated else tel.get("failure_reason") or tel.get("reason"),
            "note": "Draft only. Review and edit, then approve to publish."}


class StoryEditIn(BaseModel):
    title: Optional[str] = None
    sections: Optional[dict] = None
    media: Optional[list[dict]] = None
    product_id: Optional[int] = None


@router.put("/api/stories/{story_id}")
def story_edit(story_id: int, body: StoryEditIn, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _my_artisan(current_user, db)
    s = db.query(CraftStory).filter(CraftStory.id == story_id, CraftStory.artisan_id == art.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Story not found.")
    if body.title is not None:
        s.title = body.title[:220]
    if body.sections is not None:
        s.sections = {k: str(v)[:6000] for k, v in body.sections.items() if k in ("introduction", "journey", "making_process", "cultural_heritage")}
    if body.media is not None:
        s.media = [m for m in body.media if str(m.get("url", "")).startswith("/uploads/")][:20]
    if body.product_id is not None:
        s.product_id = body.product_id or None
    s.version += 1
    s.status = "draft"  # any edit requires re-approval
    db.commit()
    return {"id": s.id, "version": s.version, "status": s.status}


@router.post("/api/stories/{story_id}/approve")
def story_approve(story_id: int, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _my_artisan(current_user, db)
    s = db.query(CraftStory).filter(CraftStory.id == story_id, CraftStory.artisan_id == art.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Story not found.")
    s.status = "published"
    s.approved_at = datetime.now(timezone.utc)
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="story_approved_published",
                    entity_type="craft_story", entity_id=str(s.id), details={"version": s.version}))
    db.commit()
    return {"id": s.id, "status": s.status, "public_path": f"/stories/{s.id}"}


@router.get("/api/stories/mine")
def my_stories(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _my_artisan(current_user, db)
    return [{"id": s.id, "title": s.title, "status": s.status, "version": s.version, "sections": s.sections, "media": s.media,
             "product_id": s.product_id, "updated_at": s.updated_at.isoformat()}
            for s in db.query(CraftStory).filter(CraftStory.artisan_id == art.id).order_by(CraftStory.updated_at.desc()).all()]


@router.get("/api/stories/public/{story_id}")
def public_story(story_id: int, db: Session = Depends(get_db)):
    s = db.query(CraftStory).filter(CraftStory.id == story_id, CraftStory.status == "published").first()
    if not s:
        raise HTTPException(status_code=404, detail="Story not found.")
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == s.artisan_id).first()
    tp = db.query(TrustPassport).filter(TrustPassport.artisan_id == art.id, TrustPassport.status == "active").first()
    product = db.query(Product).filter(Product.id == s.product_id, Product.status == "published").first() if s.product_id else None
    related = db.query(Product).filter(Product.artisan_id == art.id, Product.status == "published").limit(6).all()
    return {
        "id": s.id, "title": s.title, "language": s.language, "sections": s.sections, "media": s.media,
        "narration_audio_url": s.narration_audio_url, "approved_at": s.approved_at.isoformat() if s.approved_at else None,
        "artisan": {"id": art.id, "name": art.display_name, "craft": art.primary_craft, "district": art.district, "state": art.state,
                    "years_experience": art.years_experience, "avatar_url": art.avatar_url, "verification_status": art.verification_status},
        "trust_passport": {"kalai_artisan_id": tp.kalai_artisan_id, "public_path": f"/trust/{tp.kalai_artisan_id}"} if tp else None,
        "product": {"id": product.id, "title": product.title_en, "price": product.selling_price, "category": product.category} if product else None,
        "related_products": [{"id": p.id, "title": p.title_en, "price": p.selling_price, "category": p.category} for p in related],
    }
