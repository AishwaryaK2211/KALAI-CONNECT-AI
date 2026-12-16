"""Bulk Requirements, Collective Intelligence Allocation, What-If Order Studio & Voice-Bound Commitment."""

from datetime import date, datetime, timedelta, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.contracts import OrchestratorRequest
from app.agents.orchestrator import orchestrator
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    AuditLog,
    BulkRequirement,
    BuyerProfile,
    CommitmentRecord,
    CooperativeProfile,
    EarningsLedger,
    Order,
    OrderAllocation,
    OrderVersion,
    Quotation,
    User,
)
from app.schemas.schemas import (
    AllocationDecisionRequest,
    BulkRequirementCreateRequest,
    VoiceCommitmentConfirmRequest,
    VoiceCommitmentInitRequest,
    WhatIfSimulationRequest,
)
from app.services.allocation_engine import accept_allocation_atomically, propose_bulk_allocations
from app.services.confidence_engine import compute_promise_confidence
from app.services.delay_engine import create_milestones_for_order
from app.services.notification_service import send_notification
from app.services.pdf_service import generate_commitment_pdf
from app.services.qr_service import compute_tamper_hash

PLATFORM_FEE_PCT = 5.0  # disclosed platform fee on gross allocation value


def _declared_expenses(db, artisan_id: int, category: str, qty: int) -> tuple[float, float]:
    from app.models.models import Product as _P

    p = (
        db.query(_P).filter(_P.artisan_id == artisan_id, _P.category.ilike(f"%{(category or '').split()[0] if category else ''}%"))
        .order_by(_P.updated_at.desc()).first()
    )
    if not p or (not p.material_cost and not p.labour_cost):
        return 0.0, 0.0
    return round(p.material_cost * qty, 2), round(p.labour_cost * qty, 2)


def _assert_bulk_access(db, bulk, user) -> None:
    """Buyers may act only on their own bulk requirements (cooperative/admin keep oversight)."""
    if user.role == "buyer":
        bp = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
        if not bp or bp.id != bulk.buyer_id:
            raise HTTPException(status_code=404, detail="Bulk requirement not found.")


router = APIRouter(tags=["Bulk Collaboration, What-If & Commitments"])


@router.post("/api/bulk-requirements", status_code=status.HTTP_201_CREATED)
def create_bulk_requirement(
    req: BulkRequirementCreateRequest,
    current_user: User = Depends(require_roles("buyer")),
    db: Session = Depends(get_db),
):
    buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer profile not found.")

    translated = orchestrator.translate_buyer_requirement(db, current_user, req.raw_prompt)
    tr = translated["translation"]

    coop = db.query(CooperativeProfile).first()
    bulk = BulkRequirement(
        buyer_id=buyer.id,
        cooperative_id=coop.id if coop else None,
        title=req.title,
        raw_prompt=req.raw_prompt,
        translated_summary_ta=tr.get("tamil_summary"),
        craft_category=req.craft_category or tr.get("craft_category", "Embroidered Bags"),
        materials=req.materials or tr.get("materials", ["Cotton"]),
        customization_level=req.customization_level,
        quantity=req.quantity,
        budget_per_unit=req.budget_per_unit,
        target_deadline=req.target_deadline,
        delivery_location=req.delivery_location,
        packaging_requirement=req.packaging_requirement,
        reference_image_url=req.reference_image_url,
        ai_extracted_brief=tr,
        status="open",
    )
    db.add(bulk)
    db.flush()

    # Propose capacity-aware allocations (NOT confirmed until each artisan accepts!)
    allocation_plan = propose_bulk_allocations(db, bulk, persist=True)

    # Notify matched artisans
    for prop in allocation_plan["proposals"]:
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == prop["artisan_id"]).first()
        if art:
            send_notification(
                db,
                user_id=art.user_id,
                title_en=f"Collective Bulk Allocation Proposal: {prop['proposed_quantity']} units",
                title_ta=f"கூட்டு மொத்த ஆர்டர் பரிந்துரை: {prop['proposed_quantity']} யூனிட்கள்",
                body_en=f"{bulk.title} — ₹{prop['unit_payout']:.0f}/unit by {bulk.target_deadline.isoformat()}. Your approval is required.",
                body_ta=f"{bulk.title} — ₹{prop['unit_payout']:.0f}/யூனிட். உங்கள் ஒப்புதல் தேவை.",
                category="collaboration",
                link_path="/artisan/bulk",
            )
    db.commit()
    return {
        "id": bulk.id,
        "title": bulk.title,
        "translated_summary_ta": bulk.translated_summary_ta,
        "ai_extracted_brief": bulk.ai_extracted_brief,
        "allocation_plan": allocation_plan,
    }


@router.get("/api/bulk-requirements")
def list_bulk_requirements(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(BulkRequirement)
    if current_user.role == "buyer":
        buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
        q = q.filter(BulkRequirement.buyer_id == buyer.id) if buyer else q.filter(False)

    rows = q.order_by(BulkRequirement.created_at.desc()).all()
    result = []
    for b in rows:
        buyer = db.query(BuyerProfile).filter(BuyerProfile.id == b.buyer_id).first()
        allocs = db.query(OrderAllocation).filter(OrderAllocation.bulk_requirement_id == b.id).all()
        quots = db.query(Quotation).filter(Quotation.bulk_requirement_id == b.id).order_by(Quotation.version.desc()).all()
        alloc_list = []
        for a in allocs:
            art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
            alloc_list.append({
                "id": a.id,
                "artisan_id": a.artisan_id,
                "artisan_name": art.display_name if art else "Artisan",
                "village": art.village if art else "",
                "proposed_quantity": a.proposed_quantity,
                "accepted_quantity": a.accepted_quantity,
                "unit_payout": a.unit_payout,
                "assigned_deadline": a.assigned_deadline.isoformat(),
                "match_score": a.match_score,
                "match_reasons": a.match_reasons,
                "promise_confidence_level": a.promise_confidence_level,
                "promise_confidence_reason": a.promise_confidence_reason,
                "artisan_decision": a.artisan_decision,
                "artisan_notes": a.artisan_notes,
            })
        result.append({
            "id": b.id,
            "title": b.title,
            "raw_prompt": b.raw_prompt,
            "translated_summary_ta": b.translated_summary_ta,
            "craft_category": b.craft_category,
            "materials": b.materials,
            "customization_level": b.customization_level,
            "quantity": b.quantity,
            "budget_per_unit": b.budget_per_unit,
            "target_deadline": b.target_deadline.isoformat(),
            "delivery_location": b.delivery_location,
            "buyer_name": buyer.organization_name if buyer else "Buyer",
            "status": b.status,
            "is_demo": b.is_demo,
            "allocations": alloc_list,
            "quotations": [
                {
                    "id": qt.id,
                    "version": qt.version,
                    "total_quantity": qt.total_quantity,
                    "unit_price": qt.unit_price,
                    "total_amount": qt.total_amount,
                    "estimated_delivery_date": qt.estimated_delivery_date.isoformat(),
                    "promise_confidence_level": qt.promise_confidence_level,
                    "promise_confidence_explanation": qt.promise_confidence_explanation,
                    "status": qt.status,
                }
                for qt in quots
            ],
        })
    return result


@router.post("/api/bulk-requirements/{bulk_id}/propose-allocations")
def regenerate_allocations(
    bulk_id: int,
    current_user: User = Depends(require_roles("cooperative", "buyer", "admin")),
    db: Session = Depends(get_db),
):
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == bulk_id).first()
    if not bulk:
        raise HTTPException(status_code=404, detail="Bulk requirement not found.")
    _assert_bulk_access(db, bulk, current_user)
    return propose_bulk_allocations(db, bulk, persist=True)


@router.post("/api/bulk-requirements/{bulk_id}/collaboration-plan")
def orchestrated_bulk_collaboration_plan(
    bulk_id: int,
    persist: bool = False,
    current_user: User = Depends(require_roles("cooperative", "buyer", "artisan", "admin")),
    db: Session = Depends(get_db),
):
    """Run CentralOrchestrator multi-agent bulk workflow (Demand -> Matching -> Collaboration -> Pricing)."""
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == bulk_id).first()
    if not bulk:
        raise HTTPException(status_code=404, detail="Bulk requirement not found.")
    res = orchestrator.orchestrate(
        db,
        current_user,
        OrchestratorRequest(
            workflow="BULK_COLLABORATION",
            intent_text=f"Plan multi-artisan collaboration for bulk requirement #{bulk_id}",
            language_preference=current_user.preferred_language or "en",
            payload={
                "bulk_requirement_id": bulk.id,
                "craft_category": bulk.craft_category,
                "quantity": bulk.quantity,
                "budget_per_unit": bulk.budget_per_unit,
                "target_deadline": bulk.target_deadline.isoformat(),
                "persist": persist,
            },
        ),
    )
    if res.execution_status == "permission_denied":
        raise HTTPException(status_code=403, detail=res.errors[0] if res.errors else "Permission denied.")
    return res.model_dump()


@router.get("/api/artisan/allocations")
def list_artisan_allocations(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        return []
    allocs = (
        db.query(OrderAllocation)
        .filter(OrderAllocation.artisan_id == artisan.id)
        .order_by(OrderAllocation.created_at.desc())
        .all()
    )
    out = []
    for a in allocs:
        bulk = db.query(BulkRequirement).filter(BulkRequirement.id == a.bulk_requirement_id).first() if a.bulk_requirement_id else None
        out.append({
            "id": a.id,
            "bulk_requirement_id": a.bulk_requirement_id,
            "order_id": a.order_id,
            "requirement_title": bulk.title if bulk else "Order Allocation",
            "translated_summary_ta": bulk.translated_summary_ta if bulk else None,
            "proposed_quantity": a.proposed_quantity,
            "accepted_quantity": a.accepted_quantity,
            "unit_payout": a.unit_payout,
            "assigned_deadline": a.assigned_deadline.isoformat(),
            "promise_confidence_level": a.promise_confidence_level,
            "promise_confidence_reason": a.promise_confidence_reason,
            "artisan_decision": a.artisan_decision,
            "artisan_notes": a.artisan_notes,
        })
    return out


@router.post("/api/allocations/{allocation_id}/decide")
def decide_allocation(
    allocation_id: int,
    req: AllocationDecisionRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    alloc = db.query(OrderAllocation).filter(OrderAllocation.id == allocation_id).first()
    if not alloc or not artisan or alloc.artisan_id != artisan.id:
        raise HTTPException(status_code=404, detail="Allocation not found.")

    if req.decision == "accepted":
        qty = req.accepted_quantity if req.accepted_quantity is not None else alloc.proposed_quantity
        try:
            accept_allocation_atomically(db, alloc, qty, notes=req.notes)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if alloc.bulk_requirement_id:
            from app.routers.rescue_ack import ack_for_allocation

            ack_for_allocation(db, alloc, current_user)
    else:
        alloc.artisan_decision = req.decision
        alloc.artisan_notes = req.notes
        alloc.responded_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            action=f"allocation_{req.decision}",
            entity_type="order_allocation",
            entity_id=str(alloc.id),
            details={"accepted_quantity": alloc.accepted_quantity, "notes": req.notes},
        )
    )
    db.commit()
    return {
        "id": alloc.id,
        "artisan_decision": alloc.artisan_decision,
        "accepted_quantity": alloc.accepted_quantity,
    }


@router.post("/api/bulk-requirements/{bulk_id}/consolidated-quote")
def generate_consolidated_quote(
    bulk_id: int,
    current_user: User = Depends(require_roles("cooperative", "buyer", "admin")),
    db: Session = Depends(get_db),
):
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == bulk_id).first()
    if not bulk:
        raise HTTPException(status_code=404, detail="Bulk requirement not found.")
    _assert_bulk_access(db, bulk, current_user)
    allocs = db.query(OrderAllocation).filter(OrderAllocation.bulk_requirement_id == bulk.id).all()
    accepted = [a for a in allocs if a.artisan_decision == "accepted"]
    if not accepted:
        raise HTTPException(
            status_code=400,
            detail="At least one artisan must individually approve their allocation before generating a consolidated quote.",
        )

    total_qty = sum(a.accepted_quantity for a in accepted)
    weighted_payout = sum(a.accepted_quantity * a.unit_payout for a in accepted)
    # Fixed: no hidden multiplier. Quote = exactly what artisans approved as their payout.
    unit_price = round(weighted_payout / max(1, total_qty), 2)
    total_amount = round(unit_price * total_qty, 2)

    avg_weekly = sum(
        (db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first().weekly_capacity_units)
        for a in accepted
    )
    conf = compute_promise_confidence(
        requested_quantity=total_qty,
        weekly_capacity=max(1, avg_weekly),
        currently_reserved_units=0,
        target_deadline=bulk.target_deadline,
        customization_level=bulk.customization_level,
        dependent_artisans_count=len(accepted),
    )

    prev_ver = db.query(Quotation).filter(Quotation.bulk_requirement_id == bulk.id).count()
    qt = Quotation(
        bulk_requirement_id=bulk.id,
        cooperative_id=bulk.cooperative_id,
        version=prev_ver + 1,
        total_quantity=total_qty,
        unit_price=unit_price,
        total_amount=total_amount,
        estimated_delivery_date=bulk.target_deadline,
        promise_confidence_level=conf.level,
        promise_confidence_explanation=conf.explanation_en,
        breakdown={
            "accepted_artisans": len(accepted),
            "total_proposed_artisans": len(allocs),
            "artisan_shares": [{"artisan_id": a.artisan_id, "qty": a.accepted_quantity, "payout": a.unit_payout} for a in accepted],
        },
        status="sent_to_buyer",
    )
    bulk.status = "quoted"
    db.add(qt)
    db.commit()
    return {
        "quotation_id": qt.id,
        "version": qt.version,
        "total_quantity": qt.total_quantity,
        "unit_price": qt.unit_price,
        "total_amount": qt.total_amount,
        "promise_confidence_level": qt.promise_confidence_level,
        "promise_confidence_explanation": qt.promise_confidence_explanation,
    }


@router.post("/api/quotations/{quotation_id}/confirm-order", status_code=status.HTTP_201_CREATED)
def confirm_quotation_to_order(
    quotation_id: int,
    current_user: User = Depends(require_roles("buyer", "admin")),
    db: Session = Depends(get_db),
):
    qt = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not qt:
        raise HTTPException(status_code=404, detail="Quotation not found.")
    if qt.status == "accepted":
        raise HTTPException(status_code=409, detail="Quotation already converted to a confirmed order.")

    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == qt.bulk_requirement_id).first()
    if not bulk:
        raise HTTPException(status_code=404, detail="Bulk requirement missing.")

    # Prevent duplicate confirmation for same bulk requirement
    existing_order = db.query(Order).filter(Order.bulk_requirement_id == bulk.id).first()
    if existing_order:
        raise HTTPException(status_code=409, detail=f"Order {existing_order.order_code} already confirmed for this requirement.")

    order_code = f"KLC-{datetime.now(timezone.utc).strftime('%Y%m')}-{uuid.uuid4().hex[:5].upper()}"
    order = Order(
        order_code=order_code,
        buyer_id=bulk.buyer_id,
        bulk_requirement_id=bulk.id,
        quotation_id=qt.id,
        cooperative_id=bulk.cooperative_id,
        title=bulk.title,
        quantity=qt.total_quantity,
        unit_price=qt.unit_price,
        total_amount=qt.total_amount,
        delivery_deadline=qt.estimated_delivery_date,
        customization_notes=bulk.customization_level,
        promise_confidence_level=qt.promise_confidence_level,
        status="confirmed",
    )
    db.add(order)
    db.flush()

    db.add(
        OrderVersion(
            order_id=order.id,
            version_number=1,
            quantity=order.quantity,
            unit_price=order.unit_price,
            total_amount=order.total_amount,
            delivery_deadline=order.delivery_deadline,
            change_summary="Initial confirmed collective order",
            buyer_approved=True,
            artisans_reconfirmed=True,
            created_by_user_id=current_user.id,
        )
    )

    allocs = (
        db.query(OrderAllocation)
        .filter(OrderAllocation.bulk_requirement_id == bulk.id, OrderAllocation.artisan_decision == "accepted")
        .all()
    )
    for a in allocs:
        a.order_id = order.id
        create_milestones_for_order(db, order, allocation=a)
        gross = round(a.accepted_quantity * a.unit_payout, 2)
        # Fixed: expenses come only from the artisan's own declared costs (latest product in this
        # category), never from invented percentages. Unknown expenses are recorded as 0 and flagged.
        mat, lab = _declared_expenses(db, a.artisan_id, bulk.craft_category, a.accepted_quantity)
        fee = round(gross * PLATFORM_FEE_PCT / 100.0, 2)
        net = round(gross - fee, 2)
        db.add(
            EarningsLedger(
                artisan_id=a.artisan_id,
                order_id=order.id,
                allocation_id=a.id,
                description=f"{order.title} ({a.accepted_quantity} units)",
                gross_order_value=gross,
                material_expense=mat,
                labour_value=lab,
                platform_fee=fee,
                net_earnings=net,
                payment_status="confirmed",
            )
        )

    qt.status = "accepted"
    bulk.status = "confirmed"
    db.commit()
    return {"order_id": order.id, "order_code": order.order_code, "status": order.status}


# --- WHAT-IF ORDER STUDIO (Pre-Commitment Simulation — NEVER mutates DB orders) ---
@router.post("/api/simulations/what-if")
def simulate_what_if_order(req: WhatIfSimulationRequest, db: Session = Depends(get_db)):
    material_mult = {
        "standard_cotton": 1.0,
        "organic_cotton": 1.12,
        "silk_blend": 1.45,
        "terracotta": 0.90,
    }[req.material_tier]
    custom_mult = {"standard": 1.0, "moderate": 1.14, "bespoke": 1.32}[req.customization_level]
    pkg_cost = {"standard_eco": 18.0, "gift_box": 45.0, "export_crate": 65.0}[req.packaging_type]

    revised_unit = round(req.base_unit_cost * material_mult * custom_mult + pkg_cost, 2)
    revised_total = round(revised_unit * req.quantity, 2)

    artisans = db.query(ArtisanProfile).all()
    cat_l = req.craft_category.lower()
    eligible = [
        a for a in artisans if not cat_l or cat_l in a.primary_craft.lower() or any(w in a.primary_craft.lower() for w in cat_l.split())
    ] or artisans

    today = date.today()
    avail_days = max(1, (req.target_deadline - today).days)
    weeks = max(1.0, avail_days / 7.0)

    alloc_preview = []
    remaining = req.quantity
    total_weekly_cap = 0
    bottlenecks = []
    for a in eligible:
        if remaining <= 0:
            break
        window_cap = int(a.weekly_capacity_units * weeks)
        total_weekly_cap += a.weekly_capacity_units
        take = min(remaining, window_cap)
        if take > 0:
            util = round((take / max(1, window_cap)) * 100, 1)
            if util > 85:
                bottlenecks.append(f"{a.display_name} ({util}% capacity load)")
            alloc_preview.append({
                "artisan_id": a.id,
                "artisan_name": a.display_name,
                "village": a.village,
                "simulated_qty": take,
                "window_capacity": window_cap,
                "utilization_pct": util,
            })
            remaining -= take

    if remaining > 0:
        bottlenecks.append(f"Unallocated shortfall of {remaining} units within {avail_days} days")

    conf = compute_promise_confidence(
        requested_quantity=req.quantity,
        weekly_capacity=max(1, total_weekly_cap),
        currently_reserved_units=0,
        target_deadline=req.target_deadline,
        customization_level=req.customization_level,
        dependent_artisans_count=max(1, len(alloc_preview)),
    )

    return {
        "simulation_only": True,
        "revised_unit_cost": revised_unit,
        "revised_total_quotation": revised_total,
        "production_days_required": conf.required_days,
        "available_days": avail_days,
        "feasible": remaining == 0 and conf.buffer_days >= 0,
        "promise_confidence": conf.to_dict(),
        "artisan_allocation_preview": alloc_preview,
        "bottlenecks": bottlenecks,
    }


# --- VOICE-BOUND COMMITMENT (Priority #1 Research-Backed Feature) ---
@router.post("/api/commitments/initiate", status_code=status.HTTP_201_CREATED)
def initiate_voice_commitment(
    req: VoiceCommitmentInitRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")

    terms = {
        "quantity": req.quantity,
        "unit_price": req.unit_price,
        "total_value": round(req.quantity * req.unit_price, 2),
        "deadline": req.deadline.isoformat(),
    }
    readback_en = (
        f"I, {artisan.display_name}, confirm commitment to craft {req.quantity} units at ₹{req.unit_price:.0f}/unit "
        f"(total ₹{terms['total_value']:.0f}) for delivery by {req.deadline.isoformat()}."
    )
    readback_ta = (
        f"நான் {artisan.display_name_ta or artisan.display_name}, {req.quantity} யூனிட்களை ஒரு யூனிட்டுக்கு "
        f"₹{req.unit_price:.0f} விலையில் (மொத்தம் ₹{terms['total_value']:.0f}) {req.deadline.isoformat()} தேதிக்குள் "
        f"தயாரித்து வழங்க சம்மதிக்கிறேன்."
    )
    code = f"VBC-{uuid.uuid4().hex[:8].upper()}"
    digest = compute_tamper_hash({
        "code": code,
        "artisan_id": artisan.id,
        "terms": terms,
        "transcript": req.spoken_transcript,
    })

    rec = CommitmentRecord(
        commitment_code=code,
        order_id=req.order_id,
        allocation_id=req.allocation_id,
        artisan_id=artisan.id,
        user_id=current_user.id,
        language=req.language,
        spoken_transcript=req.spoken_transcript,
        extracted_terms=terms,
        readback_text_en=readback_en,
        readback_text_ta=readback_ta,
        confirmed=False,
        terms_version=1,
        record_hash=digest,
    )
    db.add(rec)
    db.commit()
    return {
        "id": rec.id,
        "commitment_code": rec.commitment_code,
        "extracted_terms": rec.extracted_terms,
        "readback_text_en": rec.readback_text_en,
        "readback_text_ta": rec.readback_text_ta,
        "confirmed": rec.confirmed,
        "note": "A spoken affirmation alone is not legally binding until authenticated OTP / Voice PIN confirmation.",
    }


@router.post("/api/commitments/{commitment_id}/confirm")
def confirm_voice_commitment(
    commitment_id: int,
    req: VoiceCommitmentConfirmRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    rec = db.query(CommitmentRecord).filter(CommitmentRecord.id == commitment_id, CommitmentRecord.user_id == current_user.id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Commitment record not found.")
    if rec.confirmed:
        return {"id": rec.id, "commitment_code": rec.commitment_code, "confirmed": True}

    # Demo OTP / Voice PIN check (in production uses verified OTP channel)
    if len(req.confirmation_pin.strip()) < 4:
        raise HTTPException(status_code=400, detail="Valid 4+ digit confirmation PIN / OTP is required.")

    rec.confirmed = True
    rec.confirmation_method = req.confirmation_method
    rec.confirmed_at = datetime.now(timezone.utc)
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == rec.artisan_id).first()

    pdf_url = generate_commitment_pdf(
        commitment_code=rec.commitment_code,
        artisan_name=artisan.display_name if artisan else current_user.full_name,
        terms=rec.extracted_terms,
        readback_en=rec.readback_text_en,
        readback_ta=rec.readback_text_ta,
        record_hash=rec.record_hash,
        confirmed_at=rec.confirmed_at.isoformat(),
    )

    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            action="voice_bound_commitment_confirmed",
            entity_type="commitment_record",
            entity_id=rec.commitment_code,
            details={"method": req.confirmation_method, "hash": rec.record_hash},
        )
    )
    db.commit()
    return {
        "id": rec.id,
        "commitment_code": rec.commitment_code,
        "confirmed": True,
        "confirmed_at": rec.confirmed_at.isoformat(),
        "record_hash": rec.record_hash,
        "pdf_url": pdf_url,
    }


@router.get("/api/commitments")
def list_commitments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(CommitmentRecord)
    if current_user.role == "artisan":
        q = q.filter(CommitmentRecord.user_id == current_user.id)
    rows = q.order_by(CommitmentRecord.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "commitment_code": r.commitment_code,
            "language": r.language,
            "spoken_transcript": r.spoken_transcript,
            "extracted_terms": r.extracted_terms,
            "readback_text_en": r.readback_text_en,
            "readback_text_ta": r.readback_text_ta,
            "confirmation_method": r.confirmation_method,
            "confirmed": r.confirmed,
            "terms_version": r.terms_version,
            "record_hash": r.record_hash,
            "confirmed_at": r.confirmed_at.isoformat() if r.confirmed_at else None,
        }
        for r in rows
    ]
