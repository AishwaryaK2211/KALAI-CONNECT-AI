"""Authentication, registration, profile, and system status routes."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    check_rate_limit,
    create_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    AuditLog,
    BuyerProfile,
    CooperativeProfile,
    User,
)
from app.schemas.schemas import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_user(db: Session, user: User) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "phone": user.phone,
        "preferred_language": user.preferred_language,
        "is_demo": user.is_demo,
    }
    if user.role == "artisan":
        prof = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
        if prof:
            data["artisan_profile"] = {
                "id": prof.id,
                "display_name": prof.display_name,
                "display_name_ta": prof.display_name_ta,
                "village": prof.village,
                "district": prof.district,
                "state": prof.state,
                "primary_craft": prof.primary_craft,
                "weekly_capacity_units": prof.weekly_capacity_units,
                "declared_min_hourly_wage": prof.declared_min_hourly_wage,
                "verification_status": prof.verification_status,
                "avatar_url": prof.avatar_url,
            }
    elif user.role == "buyer":
        prof = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
        if prof:
            data["buyer_profile"] = {
                "id": prof.id,
                "organization_name": prof.organization_name,
                "buyer_type": prof.buyer_type,
                "city": prof.city,
                "gst_verified": prof.gst_verified,
            }
    elif user.role == "cooperative":
        prof = db.query(CooperativeProfile).filter(CooperativeProfile.user_id == user.id).first()
        if prof:
            data["cooperative_profile"] = {
                "id": prof.id,
                "name": prof.name,
                "cluster_region": prof.cluster_region,
                "focus_crafts": prof.focus_crafts,
                "verification_status": prof.verification_status,
            }
    return data


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"reg:{client_ip}", max_requests=20, window_seconds=60)

    if db.query(User).filter(User.email == req.email.lower()).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        email=req.email.lower(),
        password_hash=hash_password(req.password),
        full_name=req.full_name,
        role=req.role,
        phone=req.phone,
        preferred_language=req.preferred_language,
    )
    db.add(user)
    db.flush()

    if req.role == "artisan":
        db.add(
            ArtisanProfile(
                user_id=user.id,
                display_name=req.full_name,
                village=req.village or "Kanchipuram",
                district=req.district or "Kanchipuram",
                state=req.state or "Tamil Nadu",
                primary_craft=req.primary_craft or "Handloom Weaving",
                craft_skills=[req.primary_craft or "Handloom Weaving"],
                weekly_capacity_units=req.weekly_capacity_units or 40,
                declared_min_hourly_wage=req.declared_min_hourly_wage or 150.0,
                verification_status="pending",
            )
        )
    elif req.role == "buyer":
        db.add(
            BuyerProfile(
                user_id=user.id,
                organization_name=req.organization_name or req.full_name,
                buyer_type=req.buyer_type or "boutique",
                city=req.city or "Chennai",
                state=req.state or "Tamil Nadu",
            )
        )
    elif req.role == "cooperative":
        db.add(
            CooperativeProfile(
                user_id=user.id,
                name=req.organization_name or req.full_name,
                cluster_region=req.cluster_region or "Tamil Nadu",
                focus_crafts=[req.primary_craft or "Handloom & Embroidery"],
            )
        )

    db.add(
        AuditLog(
            actor_user_id=user.id,
            actor_role=user.role,
            action="user_registered",
            entity_type="user",
            entity_id=str(user.id),
            details={"email": user.email, "role": user.role},
        )
    )
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=create_token(str(user.id), user.role, "access"),
        refresh_token=create_token(str(user.id), user.role, "refresh"),
        user=_serialize_user(db, user),
    )


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"login:{client_ip}", max_requests=40, window_seconds=60)

    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    db.add(
        AuditLog(
            actor_user_id=user.id,
            actor_role=user.role,
            action="user_login",
            entity_type="user",
            entity_id=str(user.id),
            details={"role": user.role},
        )
    )
    db.commit()

    return TokenResponse(
        access_token=create_token(str(user.id), user.role, "access"),
        refresh_token=create_token(str(user.id), user.role, "refresh"),
        user=_serialize_user(db, user),
    )


@router.post("/refresh")
def refresh_token(payload_body: dict, db: Session = Depends(get_db)):
    token = payload_body.get("refresh_token", "")
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token.")
    user = db.query(User).filter(User.id == int(payload["sub"]), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    return {
        "access_token": create_token(str(user.id), user.role, "access"),
        "token_type": "bearer",
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(db, current_user)


@router.patch("/language")
def update_language(body: dict, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lang = body.get("preferred_language", "en")
    if lang not in ("en", "ta"):
        raise HTTPException(status_code=400, detail="Supported languages: en, ta")
    current_user.preferred_language = lang
    db.commit()
    return {"preferred_language": lang}


@router.get("/system-status")
def system_status():
    return {
        "app_name": settings.APP_NAME,
        "integrations": settings.integration_status(),
    }
