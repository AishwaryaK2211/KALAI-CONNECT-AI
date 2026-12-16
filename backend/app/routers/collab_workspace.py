"""Bulk-order collaboration workspace: negotiation rounds, shared progress, deterministic earnings,
and per-artisan Digital Order Acknowledgements. Terms change only with both sides' agreement and
every artisan must still confirm their own commitment (capacity is checked on that confirmation)."""

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile, AuditLog, BulkRequirement, BuyerProfile, Order, OrderAllocation, ProductionMilestone, Quotation, User,
)
from app.models.upgrade_models import AllocationNegotiation
from app.routers.bulk_collaboration import PLATFORM_FEE_PCT, _declared_expenses
from app.services.notification_service import send_notification

router = APIRouter(tags=["Bulk Collaboration Workspace"])


def _artisan(user: User, db: Session) -> Optional[ArtisanProfile]:
    return db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()


def _buyer(user: User, db: Session) -> Optional[BuyerProfile]:
    return db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()


def earnings_for(db: Session, alloc: OrderAllocation, category: str) -> dict:
    """Deterministic individual earnings from the AGREED contribution and terms."""
    qty = alloc.accepted_quantity or 0
    gross = round(qty * alloc.unit_payout, 2)
    fee = round(gross * PLATFORM_FEE_PCT / 100.0, 2)
    mat, lab = _declared_expenses(db, alloc.artisan_id, category, qty)
    out = {
        "agreed_quantity": qty, "unit_payout": alloc.unit_payout, "gross": gross,
        "platform_fee_pct": PLATFORM_FEE_PCT, "platform_fee": fee, "net_payout": round(gross - fee, 2),
        "formula": f"{qty} units × ₹{alloc.unit_payout:g} = ₹{gross:,.2f}; minus {PLATFORM_FEE_PCT:g}% fee",
    }
    if mat or lab:
        out["declared_material_cost"] = mat
        out["your_profit_after_materials"] = round(gross - fee - mat, 2)
        out["note"] = "Material cost uses your own declared per-unit cost for this craft; labour is your own earnings."
    else:
        out["note"] = "No declared material cost on file for this craft, so profit after materials is not estimated."
    return out


@router.get("/api/bulk/{bulk_id}/workspace")
def workspace(bulk_id: int, current_user: User = Depends(require_roles("buyer", "artisan", "cooperative", "admin")),
              db: Session = Depends(get_db)):
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == bulk_id).first()
    if not bulk:
        raise HTTPException(status_code=404, detail="Bulk requirement not found.")
    allocs = db.query(OrderAllocation).filter(OrderAllocation.bulk_requirement_id == bulk.id).all()
    viewer_art = _artisan(current_user, db) if current_user.role == "artisan" else None
    if current_user.role == "buyer":
        b = _buyer(current_user, db)
        if not b or b.id != bulk.buyer_id:
            raise HTTPException(status_code=404, detail="Bulk requirement not found.")
    elif current_user.role == "artisan":
        if not viewer_art or not any(a.artisan_id == viewer_art.id for a in allocs):
            raise HTTPException(status_code=404, detail="You are not invited to this collaboration.")

    quotes = db.query(Quotation).filter(Quotation.bulk_requirement_id == bulk.id).all()
    order = db.query(Order).filter(Order.bulk_requirement_id == bulk.id).first()
    milestones = db.query(ProductionMilestone).filter(ProductionMilestone.order_id == order.id).all() if order else []
    is_owner_view = current_user.role in ("buyer", "admin", "cooperative")

    participants = []
    for a in allocs:
        mine = viewer_art is not None and a.artisan_id == viewer_art.id
        # Artisans see only ACCEPTED co-collaborators (never others' payouts); the buyer sees everyone invited.
        if not is_owner_view and not mine and a.artisan_decision != "accepted":
            continue
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
        negs = db.query(AllocationNegotiation).filter(AllocationNegotiation.allocation_id == a.id).order_by(AllocationNegotiation.id).all()
        agreed = next((n for n in reversed(negs) if n.status == "accepted"), None)
        ms = [m for m in milestones if m.artisan_id == a.artisan_id]
        row = {
            "allocation_id": a.id, "artisan_id": a.artisan_id, "artisan_name": art.display_name if art else "Artisan",
            "craft": art.primary_craft if art else None, "district": art.district if art else None,
            "decision": a.artisan_decision, "proposed_quantity": a.proposed_quantity, "accepted_quantity": a.accepted_quantity,
            "deadline": a.assigned_deadline.isoformat(), "responsibilities": agreed.responsibilities if agreed else None,
            "match_reasons": a.match_reasons if is_owner_view or mine else None,
            "progress": {"completed": len([m for m in ms if m.status == "completed"]), "total": len(ms),
                         "stages": [{"stage": m.stage_label, "status": m.status, "expected": m.expected_date.isoformat()} for m in ms]},
            "is_you": mine,
        }
        if is_owner_view or mine:
            row["unit_payout"] = a.unit_payout
            row["negotiations"] = [{"id": n.id, "by": n.proposed_by_role, "quantity": n.quantity, "unit_payout": n.unit_payout,
                                    "deadline": n.deadline.isoformat(), "responsibilities": n.responsibilities, "notes": n.notes,
                                    "status": n.status, "created_at": n.created_at.isoformat()} for n in negs]
            row["earnings"] = earnings_for(db, a, bulk.craft_category) if a.artisan_decision == "accepted" else None
        participants.append(row)

    accepted_qty = sum(a.accepted_quantity or 0 for a in allocs if a.artisan_decision == "accepted")
    return {
        "bulk": {"id": bulk.id, "title": bulk.title, "craft_category": bulk.craft_category, "quantity": bulk.quantity,
                 "budget_per_unit": bulk.budget_per_unit if is_owner_view else None, "deadline": bulk.target_deadline.isoformat(),
                 "status": bulk.status, "customization_level": bulk.customization_level, "brief": bulk.raw_prompt},
        "coverage": {"required": bulk.quantity, "committed": accepted_qty, "remaining": max(0, bulk.quantity - accepted_qty)},
        "participants": participants,
        "quotations": [{"id": q.id, "status": q.status, "unit_price": getattr(q, "unit_price", None),
                        "total_amount": getattr(q, "total_amount", None)} for q in quotes] if is_owner_view else [],
        "order": {"id": order.id, "order_code": order.order_code, "status": order.status} if order else None,
        "viewer_role": current_user.role,
    }


class CounterIn(BaseModel):
    quantity: int = Field(ge=1)
    unit_payout: float = Field(gt=0)
    deadline: date
    responsibilities: Optional[str] = Field(default=None, max_length=1000)
    notes: Optional[str] = Field(default=None, max_length=1000)


@router.post("/api/allocations/{allocation_id}/counter")
def artisan_counter(allocation_id: int, body: CounterIn, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan(current_user, db)
    a = db.query(OrderAllocation).filter(OrderAllocation.id == allocation_id).first()
    if not a or not art or a.artisan_id != art.id:
        raise HTTPException(status_code=404, detail="Allocation not found.")
    if a.artisan_decision in ("accepted", "declined"):
        raise HTTPException(status_code=409, detail=f"Allocation already {a.artisan_decision}.")
    if body.deadline < date.today():
        raise HTTPException(status_code=422, detail="Deadline cannot be in the past.")
    db.query(AllocationNegotiation).filter(AllocationNegotiation.allocation_id == a.id, AllocationNegotiation.status == "pending") \
        .update({"status": "superseded"})
    n = AllocationNegotiation(allocation_id=a.id, proposed_by_user_id=current_user.id, proposed_by_role="artisan", **body.model_dump())
    db.add(n)
    a.artisan_decision = "negotiating"
    a.artisan_notes = body.notes
    a.responded_at = datetime.now(timezone.utc)
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == a.bulk_requirement_id).first()
    buyer = db.query(BuyerProfile).filter(BuyerProfile.id == bulk.buyer_id).first() if bulk else None
    if buyer:
        send_notification(db, user_id=buyer.user_id, title_en=f"{art.display_name} proposed new terms",
                          body_en=f"{body.quantity} units at ₹{body.unit_payout:g}/unit by {body.deadline.isoformat()} for '{bulk.title}'.",
                          category="collaboration", link_path=f"/buyer/bulk/{bulk.id}")
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="allocation_counter_proposed",
                    entity_type="order_allocation", entity_id=str(a.id), details=body.model_dump(mode="json")))
    db.commit()
    return {"negotiation_id": n.id, "status": "pending", "allocation_decision": a.artisan_decision}


class RespondIn(BaseModel):
    action: str = Field(pattern="^(accept|decline)$")
    notes: Optional[str] = Field(default=None, max_length=1000)


@router.post("/api/negotiations/{negotiation_id}/respond")
def buyer_respond(negotiation_id: int, body: RespondIn, current_user: User = Depends(require_roles("buyer", "admin")), db: Session = Depends(get_db)):
    n = db.query(AllocationNegotiation).filter(AllocationNegotiation.id == negotiation_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    a = db.query(OrderAllocation).filter(OrderAllocation.id == n.allocation_id).first()
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == a.bulk_requirement_id).first()
    if current_user.role == "buyer":
        b = _buyer(current_user, db)
        if not b or b.id != bulk.buyer_id:
            raise HTTPException(status_code=404, detail="Proposal not found.")
    if n.status != "pending":
        raise HTTPException(status_code=409, detail=f"Proposal already {n.status}.")
    n.status = "accepted" if body.action == "accept" else "declined"
    n.responded_at = datetime.now(timezone.utc)
    if body.action == "accept":
        # Terms update, but the artisan must still CONFIRM — capacity is locked only on that confirmation.
        a.proposed_quantity, a.unit_payout, a.assigned_deadline = n.quantity, n.unit_payout, n.deadline
    a.artisan_decision = "proposed"
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
    send_notification(
        db, user_id=art.user_id,
        title_en="Buyer accepted your proposed terms — please confirm" if body.action == "accept" else "Buyer declined your proposed terms",
        body_en=(f"{n.quantity} units at ₹{n.unit_payout:g}/unit by {n.deadline.isoformat()}. Confirm to commit." if body.action == "accept"
                 else f"The original offer stands: {a.proposed_quantity} units at ₹{a.unit_payout:g}/unit. {body.notes or ''}"),
        category="collaboration", link_path="/artisan/collaboration")
    db.add(AuditLog(actor_user_id=current_user.id, actor_role=current_user.role, action=f"allocation_counter_{n.status}",
                    entity_type="allocation_negotiation", entity_id=str(n.id)))
    db.commit()
    return {"negotiation_id": n.id, "status": n.status, "allocation": {"proposed_quantity": a.proposed_quantity,
            "unit_payout": a.unit_payout, "deadline": a.assigned_deadline.isoformat(), "decision": a.artisan_decision}}


@router.get("/api/artisan/collaborations")
def my_collaborations(current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan(current_user, db)
    if not art:
        return []
    out = []
    for a in db.query(OrderAllocation).filter(OrderAllocation.artisan_id == art.id, OrderAllocation.bulk_requirement_id.isnot(None)).all():
        b = db.query(BulkRequirement).filter(BulkRequirement.id == a.bulk_requirement_id).first()
        if b:
            out.append({"bulk_id": b.id, "title": b.title, "decision": a.artisan_decision, "allocation_id": a.id,
                        "quantity": a.accepted_quantity or a.proposed_quantity, "deadline": a.assigned_deadline.isoformat()})
    return out


@router.get("/api/buyer/bulk-requirements")
def my_bulk(current_user: User = Depends(require_roles("buyer")), db: Session = Depends(get_db)):
    b = _buyer(current_user, db)
    rows = db.query(BulkRequirement).filter(BulkRequirement.buyer_id == b.id).order_by(BulkRequirement.created_at.desc()).all() if b else []
    out = []
    for r in rows:
        allocs = db.query(OrderAllocation).filter(OrderAllocation.bulk_requirement_id == r.id).all()
        out.append({"id": r.id, "title": r.title, "quantity": r.quantity, "status": r.status, "deadline": r.target_deadline.isoformat(),
                    "invited": len(allocs), "accepted": len([a for a in allocs if a.artisan_decision == "accepted"]),
                    "negotiating": len([a for a in allocs if a.artisan_decision == "negotiating"]),
                    "committed_units": sum(a.accepted_quantity or 0 for a in allocs if a.artisan_decision == "accepted")})
    return out
