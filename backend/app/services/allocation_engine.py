"""Capacity-Aware Multi-Artisan Allocation Engine.

Scores eligible artisans using skill fit, open capacity from Capacity Calendar,
price compatibility, location/cluster proximity, and recorded reliability.
NEVER auto-confirms an allocation; every artisan must individually approve.
"""

from datetime import date, datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.models import (
    ArtisanCapacity,
    ArtisanProfile,
    BulkRequirement,
    CapacityReservation,
    OrderAllocation,
)
from app.services.confidence_engine import compute_promise_confidence


def get_artisan_open_capacity(
    db: Session,
    artisan: ArtisanProfile,
    target_deadline: date,
    craft_category: str,
) -> tuple[int, int, bool]:
    """Return (open_units, reserved_units, materials_ready) until target_deadline."""
    today = date.today()
    days = max(7, (target_deadline - today).days)
    weeks = max(1, days // 7)

    entries = (
        db.query(ArtisanCapacity)
        .filter(
            ArtisanCapacity.artisan_id == artisan.id,
            ArtisanCapacity.week_start_date <= target_deadline,
        )
        .all()
    )

    if not entries:
        # Use artisan's declared weekly baseline if no weekly overrides exist yet
        open_units = artisan.weekly_capacity_units * weeks
        return open_units, 0, True

    total_cap = 0
    total_res = 0
    materials_ready = True
    blocked_weeks = 0
    for e in entries:
        if e.is_blocked:
            blocked_weeks += 1
            continue
        total_cap += e.total_capacity_units
        total_res += e.reserved_units
        if not e.materials_ready:
            materials_ready = False

    # Extrapolate remaining non-entered weeks from declared weekly capacity
    covered_weeks = len(entries)
    extra_weeks = max(0, weeks - covered_weeks)
    total_cap += extra_weeks * artisan.weekly_capacity_units
    open_units = max(0, total_cap - total_res)
    return open_units, total_res, materials_ready


def propose_bulk_allocations(
    db: Session,
    bulk_req: BulkRequirement,
    persist: bool = True,
) -> dict:
    """Compute feasible capacity-aware split across matching artisans."""
    artisans = (
        db.query(ArtisanProfile)
        .filter(ArtisanProfile.verification_status.in_(["verified", "pending"]))
        .all()
    )

    req_cat = bulk_req.craft_category.lower()
    req_materials = {m.lower() for m in (bulk_req.materials or [])}
    candidates = []

    for art in artisans:
        skills_text = " ".join([art.primary_craft] + (art.craft_skills or [])).lower()
        skill_fit = 1.0 if (req_cat in skills_text or any(w in skills_text for w in req_cat.split())) else 0.55
        if any(m in skills_text for m in req_materials):
            skill_fit = min(1.0, skill_fit + 0.15)

        open_units, reserved_units, materials_ready = get_artisan_open_capacity(
            db, art, bulk_req.target_deadline, bulk_req.craft_category
        )
        if open_units <= 0:
            continue

        loc_bonus = 1.0 if bulk_req.delivery_location.lower() in f"{art.district} {art.state}".lower() else 0.8
        verif_bonus = 1.0 if art.verification_status == "verified" else 0.85
        on_time = art.on_time_completion_rate if art.completed_orders_count > 0 else 0.85

        score = round((skill_fit * 45 + min(1.0, open_units / max(1, bulk_req.quantity / 4)) * 25 + verif_bonus * 15 + loc_bonus * 10 + (on_time or 0.8) * 5), 1)
        reasons = [
            f"Skill match: {art.primary_craft}",
            f"Open capacity: {open_units} units before {bulk_req.target_deadline.isoformat()}",
            f"Location: {art.village}, {art.district}",
        ]
        if art.verification_status == "verified":
            reasons.append("Admin-verified artisan profile")

        candidates.append({
            "artisan": art,
            "open_units": open_units,
            "reserved_units": reserved_units,
            "materials_ready": materials_ready,
            "score": score,
            "reasons": reasons,
        })

    candidates.sort(key=lambda c: c["score"], reverse=True)

    # Distribute target quantity proportionally up to each artisan's open capacity
    remaining = bulk_req.quantity
    proposals = []
    # Cap individual batch so collaboration distributes fairly across top matches
    max_per_artisan = max(50, int(bulk_req.quantity * 0.35))

    for c in candidates:
        if remaining <= 0:
            break
        art = c["artisan"]
        alloc_qty = min(remaining, c["open_units"], max_per_artisan)
        # Round nicely to nearest 10 if large order
        if alloc_qty >= 50 and remaining > alloc_qty:
            alloc_qty = max(10, (alloc_qty // 10) * 10)
        if alloc_qty <= 0:
            continue

        conf = compute_promise_confidence(
            requested_quantity=alloc_qty,
            weekly_capacity=art.weekly_capacity_units,
            currently_reserved_units=c["reserved_units"],
            target_deadline=bulk_req.target_deadline,
            materials_ready=c["materials_ready"],
            customization_level=bulk_req.customization_level,
            dependent_artisans_count=1,
            on_time_rate=art.on_time_completion_rate,
        )
        proposals.append({
            "artisan_id": art.id,
            "artisan_name": art.display_name,
            "village": art.village,
            "district": art.district,
            "primary_craft": art.primary_craft,
            "proposed_quantity": alloc_qty,
            "open_capacity": c["open_units"],
            "unit_payout": round(bulk_req.budget_per_unit * 0.92, 2),
            "assigned_deadline": bulk_req.target_deadline,
            "match_score": c["score"],
            "match_reasons": c["reasons"],
            "promise_confidence_level": conf.level,
            "promise_confidence_reason": conf.explanation_en,
        })
        remaining -= alloc_qty

    # Second pass if remaining > 0 and artisans still have open capacity above max_per_artisan
    if remaining > 0:
        for p in proposals:
            if remaining <= 0:
                break
            extra_room = p["open_capacity"] - p["proposed_quantity"]
            if extra_room > 0:
                add_qty = min(remaining, extra_room)
                p["proposed_quantity"] += add_qty
                remaining -= add_qty

    if persist:
        # Remove old unconfirmed proposals for this bulk requirement
        existing = (
            db.query(OrderAllocation)
            .filter(
                OrderAllocation.bulk_requirement_id == bulk_req.id,
                OrderAllocation.artisan_decision == "proposed",
            )
            .all()
        )
        for ex in existing:
            db.delete(ex)
        db.flush()

        for p in proposals:
            already = (
                db.query(OrderAllocation)
                .filter(
                    OrderAllocation.bulk_requirement_id == bulk_req.id,
                    OrderAllocation.artisan_id == p["artisan_id"],
                )
                .first()
            )
            if already:
                p["allocation_id"] = already.id
                continue
            row = OrderAllocation(
                bulk_requirement_id=bulk_req.id,
                artisan_id=p["artisan_id"],
                proposed_quantity=p["proposed_quantity"],
                accepted_quantity=0,
                unit_payout=p["unit_payout"],
                assigned_deadline=p["assigned_deadline"],
                match_score=p["match_score"],
                match_reasons=p["match_reasons"],
                promise_confidence_level=p["promise_confidence_level"],
                promise_confidence_reason=p["promise_confidence_reason"],
                artisan_decision="proposed",
            )
            db.add(row)
            db.flush()
            p["allocation_id"] = row.id

        bulk_req.status = "allocating"
        db.commit()

    allocated_total = sum(p["proposed_quantity"] for p in proposals)
    return {
        "bulk_requirement_id": bulk_req.id,
        "requested_quantity": bulk_req.quantity,
        "allocated_quantity": allocated_total,
        "unallocated_shortfall": max(0, bulk_req.quantity - allocated_total),
        "feasible": allocated_total >= bulk_req.quantity,
        "proposals": [
            {**p, "assigned_deadline": p["assigned_deadline"].isoformat()} for p in proposals
        ],
    }


def accept_allocation_atomically(
    db: Session,
    allocation: OrderAllocation,
    accepted_qty: int,
    notes: Optional[str] = None,
) -> OrderAllocation:
    """Atomically reserve artisan capacity when an artisan accepts an allocation.

    Prevents over-allocation and duplicate acceptance.
    """
    if allocation.artisan_decision == "accepted":
        raise ValueError("Allocation has already been accepted.")

    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == allocation.artisan_id).one()
    open_units, _, _ = get_artisan_open_capacity(
        db, artisan, allocation.assigned_deadline, artisan.primary_craft
    )
    if accepted_qty <= 0 or accepted_qty > open_units:
        raise ValueError(
            f"Requested quantity ({accepted_qty}) exceeds available open capacity ({open_units})."
        )

    # Lock / upsert capacity row for current week
    week_start = date.today()
    cap_row = (
        db.query(ArtisanCapacity)
        .filter(
            ArtisanCapacity.artisan_id == artisan.id,
            ArtisanCapacity.craft_category == artisan.primary_craft,
        )
        .order_by(ArtisanCapacity.week_start_date.asc())
        .with_for_update()
        .first()
    )
    if not cap_row:
        cap_row = ArtisanCapacity(
            artisan_id=artisan.id,
            week_start_date=week_start,
            craft_category=artisan.primary_craft,
            total_capacity_units=artisan.weekly_capacity_units * 4,
            reserved_units=0,
            updated_via="allocation_lock",
        )
        db.add(cap_row)
        db.flush()

    cap_row.reserved_units += accepted_qty
    allocation.accepted_quantity = accepted_qty
    allocation.artisan_decision = "accepted"
    allocation.artisan_notes = notes
    allocation.responded_at = datetime.now(timezone.utc)

    res = CapacityReservation(
        artisan_capacity_id=cap_row.id,
        allocation_id=allocation.id,
        artisan_id=artisan.id,
        units_reserved=accepted_qty,
        status="active",
    )
    db.add(res)
    db.flush()
    return allocation
