"""Complete relational SQLAlchemy models for KALAI CONNECT AI (PostgreSQL + SQLite compatible)."""

from datetime import date, datetime, timezone
from typing import Optional
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # artisan | buyer | cooperative | admin
    phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en")  # en | ta
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    artisan_profile: Mapped[Optional["ArtisanProfile"]] = relationship(back_populates="user", uselist=False)
    buyer_profile: Mapped[Optional["BuyerProfile"]] = relationship(back_populates="user", uselist=False)
    cooperative_profile: Mapped[Optional["CooperativeProfile"]] = relationship(back_populates="user", uselist=False)


class ArtisanProfile(Base):
    __tablename__ = "artisan_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    display_name_ta: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    village: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    state: Mapped[str] = mapped_column(String(100), default="Tamil Nadu")
    primary_craft: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    craft_skills: Mapped[list] = mapped_column(JSON, default=list)
    years_experience: Mapped[int] = mapped_column(Integer, default=5)
    bio_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bio_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    weekly_capacity_units: Mapped[int] = mapped_column(Integer, default=50)
    declared_min_hourly_wage: Mapped[float] = mapped_column(Float, default=150.0)
    on_time_completion_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    completed_orders_count: Mapped[int] = mapped_column(Integer, default=0)
    verification_status: Mapped[str] = mapped_column(String(32), default="pending", index=True)  # pending | verified | rejected | needs_info
    voice_pin_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="artisan_profile")
    products: Mapped[list["Product"]] = relationship(back_populates="artisan")


class BuyerProfile(Base):
    __tablename__ = "buyer_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    organization_name: Mapped[str] = mapped_column(String(180), nullable=False)
    buyer_type: Mapped[str] = mapped_column(String(64), default="boutique")  # individual | boutique | designer | wholesaler | exporter | corporate
    city: Mapped[str] = mapped_column(String(120), default="Chennai")
    state: Mapped[str] = mapped_column(String(100), default="Tamil Nadu")
    gst_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    website_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    repeat_orders_count: Mapped[int] = mapped_column(Integer, default=0)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="buyer_profile")


class CooperativeProfile(Base):
    __tablename__ = "cooperative_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    name_ta: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    cluster_region: Mapped[str] = mapped_column(String(150), nullable=False)
    focus_crafts: Mapped[list] = mapped_column(JSON, default=list)
    registration_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), default="verified")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped["User"] = relationship(back_populates="cooperative_profile")
    members: Mapped[list["CooperativeMember"]] = relationship(back_populates="cooperative")


class CooperativeMember(Base):
    __tablename__ = "cooperative_members"
    __table_args__ = (UniqueConstraint("cooperative_id", "artisan_id", name="uq_coop_artisan"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cooperative_id: Mapped[int] = mapped_column(ForeignKey("cooperative_profiles.id", ondelete="CASCADE"), nullable=False)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active")  # invited | active | declined | paused
    role_in_coop: Mapped[str] = mapped_column(String(64), default="member")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    cooperative: Mapped["CooperativeProfile"] = relationship(back_populates="members")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_ta: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    description_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    craft_technique: Mapped[str] = mapped_column(String(120), nullable=False)
    materials_declared: Mapped[list] = mapped_column(JSON, default=list)
    specifications: Mapped[dict] = mapped_column(JSON, default=dict)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    # Deterministic cost inputs
    material_cost: Mapped[float] = mapped_column(Float, default=0.0)
    labour_cost: Mapped[float] = mapped_column(Float, default=0.0)
    other_cost: Mapped[float] = mapped_column(Float, default=0.0)
    packaging_cost: Mapped[float] = mapped_column(Float, default=0.0)
    shipping_cost: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_hours: Mapped[float] = mapped_column(Float, default=5.0)
    selling_price: Mapped[float] = mapped_column(Float, nullable=False)
    suggested_min_price: Mapped[float] = mapped_column(Float, default=0.0)
    suggested_max_price: Mapped[float] = mapped_column(Float, default=0.0)
    min_order_qty: Mapped[int] = mapped_column(Integer, default=1)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=7)
    is_sample_for_demand: Mapped[bool] = mapped_column(Boolean, default=False)
    # Declared vs Observed separation
    declared_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    ai_observed_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    # Human Approval Gate
    artisan_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)  # draft | pending_approval | published | archived | flagged
    voice_transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    artisan: Mapped["ArtisanProfile"] = relationship(back_populates="products")
    images: Mapped[list["ProductImage"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    evidence_items: Mapped[list["ProductEvidence"]] = relationship(back_populates="product", cascade="all, delete-orphan")
    passport: Mapped[Optional["CraftPassport"]] = relationship(back_populates="product", uselist=False, cascade="all, delete-orphan")


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_visual_notes: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    product: Mapped["Product"] = relationship(back_populates="images")


class ProductEvidence(Base):
    __tablename__ = "product_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    claim_key: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. handwoven, natural_dye, origin_village
    claim_statement: Mapped[str] = mapped_column(String(300), nullable=False)
    evidence_status: Mapped[str] = mapped_column(String(32), default="DECLARED")  # DECLARED | AI_OBSERVED | DOCUMENT_SUPPORTED | HUMAN_VERIFIED | NOT_VERIFIED
    source_role: Mapped[str] = mapped_column(String(64), default="artisan")  # artisan | gemini_vision | cooperative | admin
    confidence_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_file_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verified_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    product: Mapped["Product"] = relationship(back_populates="evidence_items")


class CraftPassport(Base):
    __tablename__ = "craft_passports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    passport_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), unique=True, nullable=False)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id"), nullable=False)
    public_story_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    public_story_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    process_timeline: Mapped[list] = mapped_column(JSON, default=list)
    tamper_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    qr_svg_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    product: Mapped["Product"] = relationship(back_populates="passport")


class VerificationRequest(Base):
    __tablename__ = "verification_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)  # artisan_card | workshop_video | loom_photo | coop_endorsement
    document_url: Mapped[str] = mapped_column(String(500), nullable=False)  # Never exposed publicly
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)  # pending | approved | rejected | needs_info
    reviewed_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BuyerEnquiry(Base):
    __tablename__ = "buyer_enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyer_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_quantity: Mapped[int] = mapped_column(Integer, default=1)
    offered_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    target_deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)  # pending | countered | accepted | declined | converted_to_order
    artisan_reply: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    profit_assessment: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DemandGroup(Base):
    __tablename__ = "demand_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    interested_buyers_count: Mapped[int] = mapped_column(Integer, default=0)
    total_requested_qty: Mapped[int] = mapped_column(Integer, default=0)
    average_target_price: Mapped[float] = mapped_column(Float, default=0.0)
    earliest_deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_confirmed_order: Mapped[bool] = mapped_column(Boolean, default=False)  # Always separates potential demand from confirmed orders
    status: Mapped[str] = mapped_column(String(32), default="aggregating")  # aggregating | threshold_met | converted
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class BulkRequirement(Base):
    __tablename__ = "bulk_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyer_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    cooperative_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooperative_profiles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    raw_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    translated_summary_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    craft_category: Mapped[str] = mapped_column(String(100), nullable=False)
    materials: Mapped[list] = mapped_column(JSON, default=list)
    customization_level: Mapped[str] = mapped_column(String(32), default="standard")  # standard | moderate | bespoke
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_per_unit: Mapped[float] = mapped_column(Float, nullable=False)
    target_deadline: Mapped[date] = mapped_column(Date, nullable=False)
    delivery_location: Mapped[str] = mapped_column(String(150), default="Chennai")
    packaging_requirement: Mapped[str] = mapped_column(String(100), default="standard_eco")
    reference_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    ai_extracted_brief: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)  # open | allocating | quoted | confirmed | cancelled
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Quotation(Base):
    __tablename__ = "quotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bulk_requirement_id: Mapped[int] = mapped_column(ForeignKey("bulk_requirements.id", ondelete="CASCADE"), nullable=False, index=True)
    cooperative_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooperative_profiles.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    total_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    promise_confidence_level: Mapped[str] = mapped_column(String(16), default="MEDIUM")  # HIGH | MEDIUM | LOW
    promise_confidence_explanation: Mapped[str] = mapped_column(Text, default="")
    breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="draft")  # draft | awaiting_artisan_approvals | sent_to_buyer | accepted | superseded | rejected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyer_profiles.id"), nullable=False, index=True)
    bulk_requirement_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bulk_requirements.id"), nullable=True)
    quotation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("quotations.id"), nullable=True)
    cooperative_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooperative_profiles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_deadline: Mapped[date] = mapped_column(Date, nullable=False)
    customization_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color_spec: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    current_version: Mapped[int] = mapped_column(Integer, default=1)
    promise_confidence_level: Mapped[str] = mapped_column(String(16), default="HIGH")
    status: Mapped[str] = mapped_column(String(32), default="confirmed", index=True)  # pending_commitments | confirmed | in_production | change_requested | ready_dispatch | dispatched | delivered | completed | disputed
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class OrderVersion(Base):
    __tablename__ = "order_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_deadline: Mapped[date] = mapped_column(Date, nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, nullable=False)
    impact_analysis: Mapped[dict] = mapped_column(JSON, default=dict)
    buyer_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    artisans_reconfirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OrderAllocation(Base):
    __tablename__ = "order_allocations"
    __table_args__ = (UniqueConstraint("bulk_requirement_id", "artisan_id", name="uq_bulk_artisan_alloc"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bulk_requirement_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bulk_requirements.id", ondelete="CASCADE"), nullable=True, index=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    proposed_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    accepted_quantity: Mapped[int] = mapped_column(Integer, default=0)
    unit_payout: Mapped[float] = mapped_column(Float, nullable=False)
    assigned_deadline: Mapped[date] = mapped_column(Date, nullable=False)
    match_score: Mapped[float] = mapped_column(Float, default=0.0)
    match_reasons: Mapped[list] = mapped_column(JSON, default=list)
    promise_confidence_level: Mapped[str] = mapped_column(String(16), default="MEDIUM")
    promise_confidence_reason: Mapped[str] = mapped_column(Text, default="")
    artisan_decision: Mapped[str] = mapped_column(String(32), default="proposed", index=True)  # proposed | accepted | negotiating | declined | reconfirmation_needed
    artisan_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ArtisanCapacity(Base):
    __tablename__ = "artisan_capacity"
    __table_args__ = (UniqueConstraint("artisan_id", "week_start_date", "craft_category", name="uq_artisan_week_craft"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    craft_category: Mapped[str] = mapped_column(String(100), nullable=False)
    total_capacity_units: Mapped[int] = mapped_column(Integer, nullable=False)
    reserved_units: Mapped[int] = mapped_column(Integer, default=0)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    block_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    materials_ready: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_via: Mapped[str] = mapped_column(String(32), default="manual")  # manual | voice | allocation_lock
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CapacityReservation(Base):
    __tablename__ = "capacity_reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_capacity_id: Mapped[int] = mapped_column(ForeignKey("artisan_capacity.id", ondelete="CASCADE"), nullable=False)
    allocation_id: Mapped[int] = mapped_column(ForeignKey("order_allocations.id", ondelete="CASCADE"), nullable=False)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id"), nullable=False)
    units_reserved: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active")  # active | released | completed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ProductionMilestone(Base):
    __tablename__ = "production_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    allocation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("order_allocations.id", ondelete="CASCADE"), nullable=True)
    artisan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("artisan_profiles.id"), nullable=True)
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_code: Mapped[str] = mapped_column(String(64), nullable=False)
    stage_label: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_date: Mapped[date] = mapped_column(Date, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending | in_progress | completed | delayed
    updated_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)


class CollaborationRequest(Base):
    __tablename__ = "collaboration_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cooperative_id: Mapped[int] = mapped_column(ForeignKey("cooperative_profiles.id", ondelete="CASCADE"), nullable=False)
    bulk_requirement_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bulk_requirements.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    target_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | active | fulfilled | closed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommitmentRecord(Base):
    __tablename__ = "commitment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    commitment_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    allocation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("order_allocations.id", ondelete="SET NULL"), nullable=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="ta")
    spoken_transcript: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_terms: Mapped[dict] = mapped_column(JSON, nullable=False)
    readback_text_en: Mapped[str] = mapped_column(Text, nullable=False)
    readback_text_ta: Mapped[str] = mapped_column(Text, nullable=False)
    confirmation_method: Mapped[str] = mapped_column(String(32), default="otp_pin")  # otp_pin | voice_pin | authenticated_tap
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    terms_version: Mapped[int] = mapped_column(Integer, default=1)
    record_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DesignVersion(Base):
    __tablename__ = "design_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bulk_requirement_id: Mapped[Optional[int]] = mapped_column(ForeignKey("bulk_requirements.id", ondelete="CASCADE"), nullable=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyer_profiles.id"), nullable=False)
    artisan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("artisan_profiles.id"), nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    reference_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    buyer_mood_notes: Mapped[str] = mapped_column(Text, nullable=False)
    ai_draft_brief: Mapped[dict] = mapped_column(JSON, default=dict)
    tamil_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    annotations: Mapped[list] = mapped_column(JSON, default=list)
    artisan_review_status: Mapped[str] = mapped_column(String(32), default="ai_draft_pending_review")  # ai_draft_pending_review | artisan_approved | revision_requested | rejected
    buyer_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HeritageInterview(Base):
    __tablename__ = "heritage_interviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    craft_name: Mapped[str] = mapped_column(String(150), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="ta")
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    qa_transcript: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="in_progress")  # in_progress | completed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HeritageRecord(Base):
    __tablename__ = "heritage_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    interview_id: Mapped[Optional[int]] = mapped_column(ForeignKey("heritage_interviews.id"), nullable=True)
    title_en: Mapped[str] = mapped_column(String(220), nullable=False)
    title_ta: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    craft_category: Mapped[str] = mapped_column(String(100), nullable=False)
    personal_journey: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    family_lineage: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    traditional_techniques: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tools_and_materials: Mapped[list] = mapped_column(JSON, default=list)
    cultural_significance: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    advice_for_youth: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    craft_dna_recipe: Mapped[dict] = mapped_column(JSON, default=dict)
    media_urls: Mapped[list] = mapped_column(JSON, default=list)
    source_classification: Mapped[str] = mapped_column(String(64), default="ORAL_TESTIMONY")  # ORAL_TESTIMONY | ARCHIVE_SUPPORTED
    visibility: Mapped[str] = mapped_column(String(32), default="private")  # private | cooperative_only | buyers_only | public | selected_sections
    public_sections: Mapped[list] = mapped_column(JSON, default=list)
    artisan_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    moderation_status: Mapped[str] = mapped_column(String(32), default="approved")  # pending | approved | flagged
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HeritagePublication(Base):
    __tablename__ = "heritage_publications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    publication_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    heritage_record_id: Mapped[Optional[int]] = mapped_column(ForeignKey("heritage_records.id", ondelete="CASCADE"), nullable=True)
    cooperative_id: Mapped[Optional[int]] = mapped_column(ForeignKey("cooperative_profiles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    edition_label: Mapped[str] = mapped_column(String(80), default="Living Heritage Issue #1")
    pdf_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    qr_svg_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EarningsLedger(Base):
    __tablename__ = "earnings_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    artisan_id: Mapped[int] = mapped_column(ForeignKey("artisan_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    allocation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("order_allocations.id", ondelete="SET NULL"), nullable=True)
    description: Mapped[str] = mapped_column(String(220), nullable=False)
    gross_order_value: Mapped[float] = mapped_column(Float, nullable=False)
    material_expense: Mapped[float] = mapped_column(Float, default=0.0)
    labour_value: Mapped[float] = mapped_column(Float, default=0.0)
    packaging_cost: Mapped[float] = mapped_column(Float, default=0.0)
    shipping_cost: Mapped[float] = mapped_column(Float, default=0.0)
    platform_fee: Mapped[float] = mapped_column(Float, default=0.0)
    net_earnings: Mapped[float] = mapped_column(Float, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), default="quoted", index=True)  # quoted | confirmed | pending | received | refunded
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PaymentRecord(Base):
    __tablename__ = "payment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ledger_id: Mapped[int] = mapped_column(ForeignKey("earnings_ledger.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    provider: Mapped[str] = mapped_column(String(64), default="manual_confirmation")
    external_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending | confirmed | refunded
    confirmed_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_ta: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    body_en: Mapped[str] = mapped_column(Text, nullable=False)
    body_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(64), default="general")
    link_path: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Dispute(Base):
    __tablename__ = "disputes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    raised_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | investigating | resolved | dismissed
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolved_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(32), default="system")
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    user_role: Mapped[str] = mapped_column(String(32), default="system")
    workflow_name: Mapped[str] = mapped_column(String(64), default="direct_agent", index=True)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    step_order: Mapped[int] = mapped_column(Integer, default=1)
    execution_status: Mapped[str] = mapped_column(String(32), default="success", index=True)
    input_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    output_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    ai_provider: Mapped[str] = mapped_column(String(64), default="deterministic")
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    human_approval_required: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
