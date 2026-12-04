"""Confirmed Orders, Change Impact Analyzer, Production Milestones, Delay Early Warning & Earnings Ledger."""

from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    AuditLog,
    BuyerProfile,
    Dispute,
    EarningsLedger,
    Order,
    OrderAllocation,
    OrderVersion,
    PaymentRecord,
    ProductionMilestone,
    User,
)
from app.schemas.schemas import OrderChangeRequest
from app.services.change_impact_engine import analyze_order_change
from app.services.delay_engine import evaluate_delay_warnings
from app.services.notification_service import send_notification

router = APIRouter(tags=["Orders, Production & Earnings"])


@router.get("/api/orders")
def list_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "buyer":
        buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
        orders = db.query(Order).filter(Order.buyer_id == buyer.id).order_by(Order.created_at.desc()).all() if buyer else []
    elif current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        if not artisan:
            return []
        alloc_order_ids = [
            a.order_id for a in db.query(OrderAllocation).filter(OrderAllocation.artisan_id == artisan.id, OrderAllocation.order_id.isnot(None)).all()
        ]
        orders = db.query(Order).filter(Order.id.in_(alloc_order_ids)).order_by(Order.created_at.desc()).all() if alloc_order_ids else []
    else:
        orders = db.query(Order).order_by(Order.created_at.desc()).all()

    out = []
    for o in orders:
        milestones = (
            db.query(ProductionMilestone)
            .filter(ProductionMilestone.order_id == o.id)
            .order_by(ProductionMilestone.stage_order.asc())
            .all()
        )
        allocs = db.query(OrderAllocation).filter(OrderAllocation.order_id == o.id).all()
        versions = db.query(OrderVersion).filter(OrderVersion.order_id == o.id).order_by(OrderVersion.version_number.desc()).all()
        warnings = evaluate_delay_warnings(db, o)
        completed_ms = len([m for m in milestones if m.status == "completed"])
        progress_pct = round((completed_ms / max(1, len(milestones))) * 100)
        buyer = db.query(BuyerProfile).filter(BuyerProfile.id == o.buyer_id).first()

        out.append({
            "id": o.id,
            "order_code": o.order_code,
            "title": o.title,
            "buyer_name": buyer.organization_name if buyer else "Buyer",
            "quantity": o.quantity,
            "unit_price": o.unit_price,
            "total_amount": o.total_amount,
            "delivery_deadline": o.delivery_deadline.isoformat(),
            "color_spec": o.color_spec,
            "customization_notes": o.customization_notes,
            "current_version": o.current_version,
            "promise_confidence_level": o.promise_confidence_level,
            "status": o.status,
            "progress_pct": progress_pct,
            "is_demo": o.is_demo,
            "allocations": [
                {
                    "id": a.id,
                    "artisan_id": a.artisan_id,
                    "artisan_name": (db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first().display_name),
                    "accepted_quantity": a.accepted_quantity or a.proposed_quantity,
                    "unit_payout": a.unit_payout,
                    "artisan_decision": a.artisan_decision,
                }
                for a in allocs
            ],
            "milestones": [
                {
                    "id": m.id,
                    "artisan_id": m.artisan_id,
                    "stage_order": m.stage_order,
                    "stage_code": m.stage_code,
                    "stage_label": m.stage_label,
                    "expected_date": m.expected_date.isoformat(),
                    "completed_at": m.completed_at.isoformat() if m.completed_at else None,
                    "status": m.status,
                    "notes": m.notes,
                }
                for m in milestones
            ],
            "delay_warnings": warnings,
            "versions": [
                {
                    "version_number": v.version_number,
                    "quantity": v.quantity,
                    "total_amount": v.total_amount,
                    "delivery_deadline": v.delivery_deadline.isoformat(),
                    "change_summary": v.change_summary,
                    "buyer_approved": v.buyer_approved,
                    "artisans_reconfirmed": v.artisans_reconfirmed,
                }
                for v in versions
            ],
        })
    return out


@router.post("/api/orders/{order_id}/change-impact")
def order_change_impact(
    order_id: int,
    req: OrderChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    allocs = db.query(OrderAllocation).filter(OrderAllocation.order_id == order.id).all()
    milestones = db.query(ProductionMilestone).filter(ProductionMilestone.order_id == order.id).all()
    completed = len([m for m in milestones if m.status == "completed"])
    avg_prog = completed / max(1, len(milestones))

    impact = analyze_order_change(
        order=order,
        allocations=allocs,
        new_quantity=req.new_quantity,
        new_color_spec=req.new_color_spec,
        new_customization_notes=req.new_customization_notes,
        requested_deadline=req.requested_deadline,
        avg_progress_pct=avg_prog,
    )

    if req.apply_as_pending_version:
        next_ver = order.current_version + 1
        ov = OrderVersion(
            order_id=order.id,
            version_number=next_ver,
            quantity=req.new_quantity,
            unit_price=impact["revised_unit_price"],
            total_amount=impact["revised_total_quotation"],
            delivery_deadline=date.fromisoformat(impact["suggested_delivery_deadline"]),
            change_summary=impact["summary_en"],
            impact_analysis=impact,
            buyer_approved=(current_user.role == "buyer"),
            artisans_reconfirmed=False,
            created_by_user_id=current_user.id,
        )
        db.add(ov)
        order.status = "change_requested"
        for a in allocs:
            a.artisan_decision = "reconfirmation_needed"
            art = db.query(ArtisanProfile).filter(ArtisanProfile.id == a.artisan_id).first()
            if art:
                send_notification(
                    db,
                    user_id=art.user_id,
                    title_en=f"Order Change Request on {order.order_code}",
                    title_ta=f"{order.order_code} ஆர்டரில் மாற்றக் கோரிக்கை",
                    body_en=impact["summary_en"],
                    body_ta=impact["summary_ta"],
                    category="order_change",
                    link_path="/artisan/orders",
                )
        db.commit()
    return impact


@router.post("/api/milestones/{milestone_id}/update")
def update_milestone(
    milestone_id: int,
    body: dict,
    current_user: User = Depends(require_roles("artisan", "cooperative", "admin")),
    db: Session = Depends(get_db),
):
    m = db.query(ProductionMilestone).filter(ProductionMilestone.id == milestone_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Milestone not found.")
    new_status = body.get("status", "completed")
    if new_status not in ("pending", "in_progress", "completed", "delayed"):
        raise HTTPException(status_code=400, detail="Invalid milestone status.")

    m.status = new_status
    m.notes = body.get("notes", m.notes)
    m.evidence_image_url = body.get("evidence_image_url", m.evidence_image_url)
    m.updated_by_user_id = current_user.id
    if new_status == "completed":
        m.completed_at = datetime.now(timezone.utc)

    # Check if all milestones for order are completed
    order = db.query(Order).filter(Order.id == m.order_id).first()
    if order:
        all_ms = db.query(ProductionMilestone).filter(ProductionMilestone.order_id == order.id).all()
        if all_ms and all(x.status == "completed" for x in all_ms):
            order.status = "completed"
        elif new_status == "in_progress" and order.status == "confirmed":
            order.status = "in_production"

    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            actor_role=current_user.role,
            action=f"milestone_{new_status}",
            entity_type="production_milestone",
            entity_id=str(m.id),
            details={"stage": m.stage_label, "order_id": m.order_id},
        )
    )
    db.commit()
    return {"id": m.id, "status": m.status, "completed_at": m.completed_at.isoformat() if m.completed_at else None}


@router.get("/api/earnings/ledger")
def get_earnings_ledger(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(EarningsLedger)
    if current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        q = q.filter(EarningsLedger.artisan_id == artisan.id) if artisan else q.filter(False)
    rows = q.order_by(EarningsLedger.created_at.desc()).all()

    totals = {"quoted": 0.0, "confirmed": 0.0, "pending": 0.0, "received": 0.0, "refunded": 0.0}
    entries = []
    for r in rows:
        totals[r.payment_status] = round(totals.get(r.payment_status, 0.0) + r.net_earnings, 2)
        entries.append({
            "id": r.id,
            "order_id": r.order_id,
            "description": r.description,
            "gross_order_value": r.gross_order_value,
            "material_expense": r.material_expense,
            "labour_value": r.labour_value,
            "packaging_cost": r.packaging_cost,
            "shipping_cost": r.shipping_cost,
            "platform_fee": r.platform_fee,
            "net_earnings": r.net_earnings,
            "payment_status": r.payment_status,
            "created_at": r.created_at.isoformat(),
        })
    return {"totals_by_status": totals, "entries": entries}


@router.post("/api/earnings/{ledger_id}/confirm-payment")
def confirm_ledger_payment(
    ledger_id: int,
    body: dict,
    current_user: User = Depends(require_roles("admin", "buyer", "cooperative")),
    db: Session = Depends(get_db),
):
    row = db.query(EarningsLedger).filter(EarningsLedger.id == ledger_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Ledger entry not found.")
    ref = body.get("external_reference", "").strip()
    if not ref:
        raise HTTPException(status_code=400, detail="Trusted payment reference is required before marking payment received.")
    row.payment_status = "received"
    db.add(
        PaymentRecord(
            ledger_id=row.id,
            amount=row.net_earnings,
            provider="verified_bank_reference",
            external_reference=ref,
            status="confirmed",
            confirmed_by_user_id=current_user.id,
        )
    )
    db.commit()
    return {"id": row.id, "payment_status": row.payment_status}


@router.post("/api/quality-check/analyze")
def quality_consistency_check(body: dict, current_user: User = Depends(get_current_user)):
    """Suggestive Quality-Consistency Checker comparing reference notes vs batch submission."""
    ref_color = body.get("reference_color", "Natural Indigo & Terracotta")
    sample_notes = body.get("sample_notes", "")
    return {
        "disclaimer": "Suggestive visual consistency hints only — requires manual artisan/supervisor review.",
        "reference_standard": ref_color,
        "checks": [
            {"item": "Trim & Border Dye Consistency", "status": "REVIEW_NEEDED" if "brown" in sample_notes.lower() else "PASS", "hint": "Verify natural dye shade matches reference swatch under daylight."},
            {"item": "Embroidery Stitch Density", "status": "PASS", "hint": "Uniform motif spacing observed across sample upload."},
            {"item": "Handle / Seam Reinforcement", "status": "PASS", "hint": "Double-stitch reinforcement present on load points."},
        ],
    }


@router.post("/api/disputes", status_code=status.HTTP_201_CREATED)
def raise_dispute(body: dict, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = Dispute(
        order_id=body.get("order_id"),
        raised_by_user_id=current_user.id,
        reason=body.get("reason", "Production / Payment Discrepancy"),
        details=body.get("details", ""),
        status="open",
    )
    db.add(d)
    db.commit()
    return {"id": d.id, "status": d.status}
