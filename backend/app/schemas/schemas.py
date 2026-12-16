"""Pydantic request and response schemas for KALAI CONNECT AI."""

from datetime import date, datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


# --- Auth & Users ---
class RegisterRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    # Three primary roles: artisan, buyer, admin. Admin can never self-register. New "cooperative" sign-ups are
    # closed (existing cooperative accounts keep working and keep their data).
    role: str = Field(pattern="^(artisan|buyer)$")
    phone: Optional[str] = None
    preferred_language: str = Field(default="en", pattern="^(en|ta)$")
    # Role-specific optional onboarding fields
    village: Optional[str] = "Kanchipuram"
    district: Optional[str] = "Kanchipuram"
    state: Optional[str] = "Tamil Nadu"
    primary_craft: Optional[str] = "Handloom Weaving"
    weekly_capacity_units: Optional[int] = 40
    declared_min_hourly_wage: Optional[float] = 150.0
    organization_name: Optional[str] = None
    buyer_type: Optional[str] = "boutique"
    city: Optional[str] = "Chennai"
    cluster_region: Optional[str] = "Tamil Nadu"


class LoginRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


# --- Voice-to-Business & Products ---
class VoiceDraftRequest(BaseModel):
    transcript: str = Field(min_length=3)
    language: str = Field(default="ta", pattern="^(en|ta)$")
    material_cost: float = Field(default=0.0, ge=0)
    labour_cost: float = Field(default=0.0, ge=0)
    other_cost: float = Field(default=0.0, ge=0)
    estimated_hours: float = Field(default=5.0, gt=0)
    image_url: Optional[str] = None


class ProductCreateRequest(BaseModel):
    title_en: str = Field(min_length=2, max_length=200)
    title_ta: Optional[str] = None
    description_en: str = Field(min_length=5)
    description_ta: Optional[str] = None
    category: str
    craft_technique: str
    materials_declared: list[str] = Field(default_factory=list)
    specifications: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    material_cost: float = Field(ge=0)
    labour_cost: float = Field(ge=0)
    other_cost: float = Field(default=0.0, ge=0)
    packaging_cost: float = Field(default=0.0, ge=0)
    shipping_cost: float = Field(default=0.0, ge=0)
    estimated_hours: float = Field(default=5.0, gt=0)
    selling_price: float = Field(gt=0)
    min_order_qty: int = Field(default=1, ge=1)
    lead_time_days: int = Field(default=7, ge=1)
    is_sample_for_demand: bool = False
    voice_transcript: Optional[str] = None
    ai_observed_notes: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    artisan_approved: bool = False  # Must be explicitly true to publish


class ProfitCalcRequest(BaseModel):
    material_cost: float = Field(ge=0)
    labour_cost: float = Field(ge=0)
    other_cost: float = Field(default=0.0, ge=0)
    packaging_cost: float = Field(default=0.0, ge=0)
    shipping_cost: float = Field(default=0.0, ge=0)
    platform_fee_pct: float = Field(default=0.05, ge=0, le=0.25)
    offered_price: Optional[float] = Field(default=None, gt=0)
    quantity: int = Field(default=1, ge=1)
    estimated_hours: float = Field(default=5.0, gt=0)
    declared_min_hourly_wage: float = Field(default=150.0, ge=0)


class EvidenceCreateRequest(BaseModel):
    claim_key: str
    claim_statement: str
    evidence_status: str = Field(default="DECLARED", pattern="^(DECLARED|AI_OBSERVED|DOCUMENT_SUPPORTED|NOT_VERIFIED)$")
    confidence_note: Optional[str] = None
    evidence_file_url: Optional[str] = None


# --- Enquiries & Bulk ---
class EnquiryCreateRequest(BaseModel):
    product_id: int
    requested_quantity: int = Field(ge=1)
    offered_unit_price: float = Field(gt=0)
    target_deadline: Optional[date] = None
    message_en: str = Field(min_length=2)


class EnquiryRespondRequest(BaseModel):
    action: str = Field(pattern="^(accept|counter|decline)$")
    reply_message: str
    counter_price: Optional[float] = None


class BulkRequirementCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=220)
    raw_prompt: str = Field(min_length=5)
    craft_category: Optional[str] = None
    materials: list[str] = Field(default_factory=list)
    customization_level: str = Field(default="standard", pattern="^(standard|moderate|bespoke)$")
    quantity: int = Field(ge=1)
    budget_per_unit: float = Field(gt=0)
    target_deadline: date
    delivery_location: str = "Chennai"
    packaging_requirement: str = "standard_eco"
    reference_image_url: Optional[str] = None


class AllocationDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(accepted|negotiating|declined)$")
    accepted_quantity: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None


# --- What-If & Change Impact ---
class WhatIfSimulationRequest(BaseModel):
    craft_category: str = "Embroidered Bags"
    quantity: int = Field(ge=1, le=50000)
    target_deadline: date
    customization_level: str = Field(default="standard", pattern="^(standard|moderate|bespoke)$")
    material_tier: str = Field(default="organic_cotton", pattern="^(standard_cotton|organic_cotton|silk_blend|terracotta)$")
    packaging_type: str = Field(default="standard_eco", pattern="^(standard_eco|gift_box|export_crate)$")
    base_unit_cost: float = Field(default=720.0, gt=0)


class OrderChangeRequest(BaseModel):
    new_quantity: int = Field(ge=1)
    new_color_spec: Optional[str] = None
    new_customization_notes: Optional[str] = None
    requested_deadline: Optional[date] = None
    apply_as_pending_version: bool = True


# --- Voice-Bound Commitment ---
class VoiceCommitmentInitRequest(BaseModel):
    order_id: Optional[int] = None
    allocation_id: Optional[int] = None
    language: str = Field(default="ta", pattern="^(ta|en)$")
    spoken_transcript: str = Field(min_length=3)
    quantity: int = Field(ge=1)
    unit_price: float = Field(gt=0)
    deadline: date


class VoiceCommitmentConfirmRequest(BaseModel):
    confirmation_pin: str = Field(min_length=4, max_length=12)
    confirmation_method: str = Field(default="otp_pin", pattern="^(otp_pin|voice_pin|authenticated_tap)$")


# --- Capacity ---
class CapacityUpdateRequest(BaseModel):
    week_start_date: date
    craft_category: str
    total_capacity_units: int = Field(ge=0)
    is_blocked: bool = False
    block_reason: Optional[str] = None
    materials_ready: bool = True
    updated_via: str = "manual"


class VoiceCapacityRequest(BaseModel):
    utterance: str = Field(min_length=3)


# --- Custom Design Studio ---
class DesignBriefRequest(BaseModel):
    bulk_requirement_id: Optional[int] = None
    artisan_id: Optional[int] = None
    reference_image_url: Optional[str] = None
    buyer_mood_notes: str = Field(min_length=3)


class DesignReviewRequest(BaseModel):
    status: str = Field(pattern="^(artisan_approved|revision_requested|rejected)$")
    note: Optional[str] = None


# --- Heritage ---
class HeritageInterviewStartRequest(BaseModel):
    craft_name: str = Field(min_length=2)
    language: str = Field(default="ta", pattern="^(ta|en)$")


class HeritageInterviewAnswerRequest(BaseModel):
    answer_text: str = Field(min_length=2)
    media_url: Optional[str] = None


class HeritageConsentUpdateRequest(BaseModel):
    visibility: str = Field(pattern="^(private|cooperative_only|buyers_only|public|selected_sections)$")
    public_sections: list[str] = Field(default_factory=list)
    artisan_approved: bool = True


# --- Verification & Admin ---
class VerificationSubmitRequest(BaseModel):
    document_type: str = Field(pattern="^(artisan_card|workshop_video|loom_photo|coop_endorsement)$")
    document_url: str
    notes: Optional[str] = None


class AdminVerificationDecisionRequest(BaseModel):
    status: str = Field(pattern="^(approved|rejected|needs_info)$")
    reviewer_notes: str = ""


class GrowthCoachRequest(BaseModel):
    question: str = Field(min_length=2)
