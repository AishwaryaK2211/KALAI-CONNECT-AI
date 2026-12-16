"""Order cancellation, AI Cancelled-Order Rescue, and Digital Order Acknowledgements (PDF)."""

import hashlib
import json
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.graphics.barcode import qr as rl_qr
from reportlab.graphics.shapes import Drawing
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile, AuditLog, BulkRequirement, BuyerEnquiry, BuyerProfile, Order, OrderAllocation,
    ProductionMilestone, Product, User,
)
from app.models.upgrade_models import CancelledOrderRescue, OrderAcknowledgement, UserLocation
from app.routers.trust_passport import private_dir
from app.services.notification_service import send_notification
from app.services.pdf_service import _ensure_tamil_unicode_font

router = APIRouter(tags=["Cancelled Order Rescue & Acknowledgements"])
settings = get_settings()


def _artisan(user: User, db: Session) -> ArtisanProfile:
    a = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Artisan profile not found.")
    return a


# ----------------------------- Cancellation -----------------------------
class CancelIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


@router.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: int, body: CancelIn, current_user: User = Depends(require_roles("buyer", "admin")), db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if current_user.role == "buyer":
        buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
        if not buyer or buyer.id != order.buyer_id:
            raise HTTPException(status_code=404, detail="Order not found.")
    if order.status in ("cancelled", "completed", "delivered"):
        raise HTTPException(status_code=409, detail=f"Order is already {order.status}.")
    production_started = order.status in ("in_production", "change_requested", "ready_dispatch")
    order.status = "cancelled"
    db.add(AuditLog(actor_user_id=current_user.id, actor_role=current_user.role, action="order_cancelled",
                    entity_type="order", entity_id=str(order.id), details={"reason": body.reason, "production_started": production_started}))
    for al in db.query(OrderAllocation).filter(OrderAllocation.order_id == order.id).all():
        art = db.query(ArtisanProfile).filter(ArtisanProfile.id == al.artisan_id).first()
        if art:
            send_notification(
                db, user_id=art.user_id, title_en=f"Order {order.order_code} was cancelled by the buyer",
                body_en=f"Reason: {body.reason}. Open Cancelled Order Rescue to recover value from finished work and materials.",
                category="order_cancelled", link_path=f"/artisan/rescue/{order.id}",
            )
    db.commit()
    return {"id": order.id, "status": order.status, "production_started": production_started}


# ----------------------------- Rescue -----------------------------
def _order_for_artisan(order_id: int, art: ArtisanProfile, db: Session) -> tuple[Order, OrderAllocation]:
    order = db.query(Order).filter(Order.id == order_id).first()
    alloc = db.query(OrderAllocation).filter(OrderAllocation.order_id == order_id, OrderAllocation.artisan_id == art.id).first()
    if not order or not alloc:
        raise HTTPException(status_code=404, detail="Order not found for this artisan.")
    return order, alloc


@router.post("/api/rescue/{order_id}/start")
def rescue_start(order_id: int, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan(current_user, db)
    order, alloc = _order_for_artisan(order_id, art, db)
    if order.status != "cancelled":
        raise HTTPException(status_code=409, detail="Rescue is only available for cancelled orders.")
    ms = db.query(ProductionMilestone).filter(ProductionMilestone.order_id == order.id,
                                              ProductionMilestone.artisan_id == art.id).order_by(ProductionMilestone.stage_order).all()
    case = db.query(CancelledOrderRescue).filter(CancelledOrderRescue.order_id == order.id,
                                                 CancelledOrderRescue.artisan_user_id == current_user.id).first()
    if not case:
        case = CancelledOrderRescue(order_id=order.id, artisan_user_id=current_user.id)
        db.add(case)
        db.commit()
    return {
        "rescue_id": case.id,
        "status": case.status,
        "order": {"id": order.id, "order_code": order.order_code, "title": order.title, "unit_price": order.unit_price,
                  "your_quantity": alloc.accepted_quantity or alloc.proposed_quantity, "your_unit_payout": alloc.unit_payout},
        "production_record": [{"stage": m.stage_label, "status": m.status} for m in ms],
        "next_step": "Confirm how many units are complete, partly made, and which materials are unused. "
                     "Nothing is assumed — your confirmation is required before any analysis.",
    }


class MaterialLeft(BaseModel):
    name: str
    quantity: float = Field(ge=0)
    unit: str = "unit"
    unit_cost: float = Field(ge=0)


class InventoryIn(BaseModel):
    completed_units: int = Field(ge=0)
    partial_units: int = Field(ge=0)
    partial_completion_pct: float = Field(ge=0, le=100, default=50)
    unit_production_cost: float = Field(ge=0, description="Your real cost per finished unit")
    unused_materials: list[MaterialLeft] = Field(default_factory=list)
    radius_km: float = Field(default=100, gt=0, le=2000)


def _km(lat1, lon1, lat2, lon2) -> float:
    from math import asin, cos, radians, sin, sqrt
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 6371 * 2 * asin(sqrt(a))


@router.post("/api/rescue/{rescue_id}/confirm-inventory")
def rescue_confirm(rescue_id: int, body: InventoryIn, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    case = db.query(CancelledOrderRescue).filter(CancelledOrderRescue.id == rescue_id,
                                                 CancelledOrderRescue.artisan_user_id == current_user.id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Rescue case not found.")
    art = _artisan(current_user, db)
    order, alloc = _order_for_artisan(case.order_id, art, db)

    finished_value = round(body.completed_units * body.unit_production_cost, 2)
    partial_value = round(body.partial_units * body.unit_production_cost * body.partial_completion_pct / 100, 2)
    material_value = round(sum(m.quantity * m.unit_cost for m in body.unused_materials), 2)
    exposure = {
        "finished_goods_cost": finished_value,
        "partial_work_cost": partial_value,
        "unused_material_cost": material_value,
        "total_exposure": round(finished_value + partial_value + material_value, 2),
        "lost_order_revenue": round((alloc.accepted_quantity or alloc.proposed_quantity) * alloc.unit_payout, 2),
    }

    cat_words = {w for w in (art.primary_craft or "").lower().split() if len(w) > 3}
    title_words = {w for w in (order.title or "").lower().split() if len(w) > 3}
    recs: list[dict] = []
    # 1) Real, open bulk requirements in a compatible category.
    for br in db.query(BulkRequirement).filter(BulkRequirement.status == "open").all():
        hay = f"{br.craft_category} {br.title}".lower()
        overlap = [w for w in (cat_words | title_words) if w in hay]
        if not overlap:
            continue
        usable = min(body.completed_units, br.quantity)
        recs.append({
            "type": "compatible_open_requirement", "bulk_requirement_id": br.id, "title": br.title,
            "why": f"Open requirement matches '{', '.join(sorted(overlap))}'; needs {br.quantity} units at buyer budget "
                   f"₹{br.budget_per_unit:g}/unit by {br.target_deadline.isoformat()}.",
            "finished_units_usable": usable,
            "covers_your_cost": br.budget_per_unit >= body.unit_production_cost,
            "requires_your_approval_to_contact": True,
        })
    # 2) Nearby opted-in business buyers whose declared categories match.
    me = db.query(UserLocation).filter(UserLocation.user_id == current_user.id).first()
    if me:
        for loc in db.query(UserLocation).filter(UserLocation.visibility != "hidden", UserLocation.user_id != current_user.id).all():
            u = db.query(User).filter(User.id == loc.user_id, User.role == "buyer").first()
            if not u:
                continue
            cats = [str(c).lower() for c in (loc.business_categories or [])]
            hit = [c for c in cats if any(w in c for w in cat_words | title_words)]
            dist = _km(me.latitude, me.longitude, loc.latitude, loc.longitude)
            if hit and dist <= body.radius_km:
                bp = db.query(BuyerProfile).filter(BuyerProfile.user_id == u.id).first()
                recs.append({
                    "type": "nearby_opted_in_buyer", "buyer_id": bp.id if bp else None,
                    "name": bp.organization_name if bp else u.full_name, "distance_km": round(dist, 1),
                    "why": f"Opted-in buyer within {round(dist)} km lists categories: {', '.join(hit)}.",
                    "requires_your_approval_to_contact": True,
                })
    else:
        recs.append({"type": "setup", "why": "Share your area on the Artisan Map to find nearby opted-in buyers."})
    # 3) Always-available actions, derived from confirmed inventory only.
    if body.completed_units:
        recs.append({"type": "new_listing", "why": f"List the {body.completed_units} finished unit(s) on the marketplace; "
                     f"price at or above your cost ₹{body.unit_production_cost:g}/unit."})
    if body.partial_units:
        recs.append({"type": "customisation", "why": f"{body.partial_units} partly made unit(s) can be finished to a buyer's "
                     "custom spec (colour, motif, size) when an enquiry arrives."})
    if body.unused_materials:
        recs.append({"type": "material_reuse", "why": "Reuse " + ", ".join(f"{m.quantity:g} {m.unit} {m.name}" for m in body.unused_materials)
                     + f" (worth ₹{material_value:g}) in your next listing or order instead of buying new stock."})
    if not any(r["type"] in ("compatible_open_requirement", "nearby_opted_in_buyer") for r in recs):
        recs.append({"type": "note", "why": "No matching open buyer requirements exist right now. KALAI will not invent buyers; check again later."})

    case.confirmed_inventory = body.model_dump()
    case.exposure = exposure
    case.recommendations = recs
    case.status = "analysed"
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="rescue_analysed",
                    entity_type="cancelled_order_rescue", entity_id=str(case.id), details=exposure))
    db.commit()
    return {"rescue_id": case.id, "exposure": exposure, "recommendations": recs}


class ContactApproval(BaseModel):
    buyer_id: int
    message: str = Field(min_length=5, max_length=1000)


@router.post("/api/rescue/{rescue_id}/approve-contact")
def rescue_contact(rescue_id: int, body: ContactApproval, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    """Only sends after the artisan explicitly approves this specific contact."""
    case = db.query(CancelledOrderRescue).filter(CancelledOrderRescue.id == rescue_id,
                                                 CancelledOrderRescue.artisan_user_id == current_user.id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Rescue case not found.")
    allowed = {r.get("buyer_id") for r in case.recommendations or [] if r.get("type") == "nearby_opted_in_buyer"}
    if body.buyer_id not in allowed:
        raise HTTPException(status_code=403, detail="This buyer was not among the recommended opted-in buyers.")
    bp = db.query(BuyerProfile).filter(BuyerProfile.id == body.buyer_id).first()
    art = _artisan(current_user, db)
    send_notification(db, user_id=bp.user_id, title_en=f"{art.display_name} has ready craft stock",
                      body_en=body.message, category="rescue_offer", link_path=f"/artisans/{art.id}")
    case.approved_contacts = (case.approved_contacts or []) + [{"buyer_id": bp.id, "at": datetime.now(timezone.utc).isoformat()}]
    db.add(AuditLog(actor_user_id=current_user.id, actor_role="artisan", action="rescue_contact_approved",
                    entity_type="cancelled_order_rescue", entity_id=str(case.id), details={"buyer_id": bp.id}))
    db.commit()
    return {"sent": True}


# ----------------------------- Digital Order Acknowledgement -----------------------------
TERMS = [
    "This is a Digital Order Acknowledgement recording that the artisan accepted the order on the stated terms. "
    "It is not a legally qualified digital signature.",
    "Prices are per unit in INR. Any change in quantity, design or deadline requires a new acknowledgement version.",
    "Delivery timelines depend on timely confirmation of specifications and any agreed advance.",
    "Disputes are first raised through the KALAI dispute desk.",
]


def _build_pdf(code: str, version: int, payload: dict, content_hash: str) -> str:
    font = _ensure_tamil_unicode_font()
    out_dir = private_dir() / "acknowledgements"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{code}-v{version}.pdf"
    st = getSampleStyleSheet()
    esp, terra = colors.HexColor("#35241D"), colors.HexColor("#B85C38")
    h = ParagraphStyle("h", parent=st["Title"], fontName=font, fontSize=16, textColor=esp)
    b = ParagraphStyle("b", parent=st["Normal"], fontName=font, fontSize=10, leading=14, textColor=esp)
    s = ParagraphStyle("s", parent=st["Heading3"], fontName=font, fontSize=11.5, textColor=terra)
    rows = [
        ["Acknowledgement", f"{code} (version {version})"],
        ["Order reference", payload["order_reference"]],
        ["Buyer", payload["buyer"]],
        ["Artisan", payload["artisan"]],
        ["Product", payload["product"]],
        ["Quantity", str(payload["quantity"])],
        ["Agreed unit price", f"Rs. {payload['unit_price']:,.2f}"],
        ["Total", f"Rs. {payload['total']:,.2f}"],
        ["Delivery timeline", payload["delivery"]],
        ["Accepted at (UTC)", payload["accepted_at"]],
    ]
    t = Table(rows, colWidths=[45 * mm, 120 * mm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), font), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                           ("TEXTCOLOR", (0, 0), (-1, -1), esp), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8C8B8")),
                           ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F6EFE6"))]))
    widget = rl_qr.QrCodeWidget(payload["verify_url"])
    bx = widget.getBounds()
    d = Drawing(28 * mm, 28 * mm, transform=[28 * mm / (bx[2] - bx[0]), 0, 0, 28 * mm / (bx[3] - bx[1]), 0, 0])
    d.add(widget)
    story = [Paragraph("KALAI CONNECT — Digital Order Acknowledgement", h), Spacer(1, 6), t, Spacer(1, 8),
             Paragraph("Terms and conditions", s)] + [Paragraph(f"{i}. {x}", b) for i, x in enumerate(TERMS, 1)] + [
        Spacer(1, 8), Paragraph("Verify this document", s), Paragraph(payload["verify_url"], b), d,
        Paragraph(f"SHA-256: {content_hash}", b)]
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm).build(story)
    return str(out)


def create_acknowledgement(db: Session, *, actor: User, payload: dict, order_id: Optional[int] = None,
                           enquiry_id: Optional[int] = None, allocation_id: Optional[int] = None) -> OrderAcknowledgement:
    q = db.query(OrderAcknowledgement)
    if allocation_id:
        q = q.filter(OrderAcknowledgement.allocation_id == allocation_id)
    elif enquiry_id:
        q = q.filter(OrderAcknowledgement.enquiry_id == enquiry_id)
    else:
        q = q.filter(OrderAcknowledgement.order_id == order_id)
    prev = q.order_by(OrderAcknowledgement.version.desc()).first()
    version = (prev.version + 1) if prev else 1
    code = prev.ack_code.rsplit("-v", 1)[0] if prev else f"DOA-{datetime.now(timezone.utc):%Y%m%d}-{secrets.token_hex(3).upper()}"
    full_code = f"{code}-v{version}"
    payload = dict(payload, verify_url=f"{settings.PUBLIC_BASE_URL.rstrip('/')}/verify-ack/{full_code}",
                   accepted_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
    content_hash = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    path = _build_pdf(code, version, payload, content_hash)
    ack = OrderAcknowledgement(ack_code=full_code, order_id=order_id, enquiry_id=enquiry_id, allocation_id=allocation_id,
                               version=version, payload=payload,
                               content_hash=content_hash, pdf_path=path, accepted_by_user_id=actor.id)
    db.add(ack)
    db.add(AuditLog(actor_user_id=actor.id, actor_role=actor.role, action="order_acknowledgement_generated",
                    entity_type="order_acknowledgement", entity_id=full_code, details={"hash": content_hash}))
    return ack


@router.post("/api/acknowledgements/enquiry/{enquiry_id}")
def ack_for_enquiry(enquiry_id: int, current_user: User = Depends(require_roles("artisan")), db: Session = Depends(get_db)):
    art = _artisan(current_user, db)
    enq = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == enquiry_id, BuyerEnquiry.artisan_id == art.id).first()
    if not enq:
        raise HTTPException(status_code=404, detail="Enquiry not found.")
    if enq.status not in ("accepted", "converted_to_order"):
        raise HTTPException(status_code=409, detail="An acknowledgement is generated only after you accept the order.")
    buyer = db.query(BuyerProfile).filter(BuyerProfile.id == enq.buyer_id).first()
    prod = db.query(Product).filter(Product.id == enq.product_id).first()
    payload = {
        "order_reference": f"ENQ-{enq.id}", "buyer": f"{buyer.organization_name} ({buyer.city})" if buyer else "Buyer",
        "artisan": f"{art.display_name} — {art.primary_craft}, {art.district}", "product": prod.title_en if prod else "Product",
        "quantity": enq.requested_quantity, "unit_price": float(enq.offered_unit_price),
        "total": round(enq.requested_quantity * float(enq.offered_unit_price), 2),
        "delivery": f"By {enq.target_deadline.isoformat()}" if enq.target_deadline else "As agreed in conversation",
    }
    ack = create_acknowledgement(db, actor=current_user, payload=payload, enquiry_id=enq.id)
    if buyer:
        send_notification(db, user_id=buyer.user_id, title_en="Digital Order Acknowledgement ready",
                          body_en=f"{art.display_name} accepted your order. Reference {ack.ack_code}.",
                          category="acknowledgement", link_path=f"/verify-ack/{ack.ack_code}")
    db.commit()
    return {"ack_code": ack.ack_code, "version": ack.version, "content_hash": ack.content_hash,
            "download_path": f"/api/acknowledgements/{ack.ack_code}/pdf"}


def ack_for_allocation(db: Session, alloc: OrderAllocation, actor: User) -> OrderAcknowledgement:
    """Per-artisan acknowledgement of their own accepted share of a bulk order."""
    bulk = db.query(BulkRequirement).filter(BulkRequirement.id == alloc.bulk_requirement_id).first()
    art = db.query(ArtisanProfile).filter(ArtisanProfile.id == alloc.artisan_id).first()
    buyer = db.query(BuyerProfile).filter(BuyerProfile.id == bulk.buyer_id).first() if bulk else None
    payload = {
        "order_reference": f"BULK-{bulk.id}-ALLOC-{alloc.id}" if bulk else f"ALLOC-{alloc.id}",
        "buyer": f"{buyer.organization_name} ({buyer.city})" if buyer else "Buyer",
        "artisan": f"{art.display_name} — {art.primary_craft}, {art.district}",
        "product": bulk.title if bulk else "Bulk order share",
        "quantity": alloc.accepted_quantity, "unit_price": float(alloc.unit_payout),
        "total": round(alloc.accepted_quantity * float(alloc.unit_payout), 2),
        "delivery": f"By {alloc.assigned_deadline.isoformat()}",
    }
    ack = create_acknowledgement(db, actor=actor, payload=payload, allocation_id=alloc.id)
    if buyer:
        send_notification(db, user_id=buyer.user_id, title_en="Artisan committed to your bulk order",
                          body_en=f"{art.display_name} accepted {alloc.accepted_quantity} units. Reference {ack.ack_code}.",
                          category="acknowledgement", link_path=f"/verify-ack/{ack.ack_code}")
    return ack


def _can_view(ack: OrderAcknowledgement, user: User, db: Session) -> bool:
    if user.role == "admin" or ack.accepted_by_user_id == user.id:
        return True
    if ack.allocation_id:
        al = db.query(OrderAllocation).filter(OrderAllocation.id == ack.allocation_id).first()
        bulk = db.query(BulkRequirement).filter(BulkRequirement.id == al.bulk_requirement_id).first() if al else None
        b = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
        return bool(bulk and b and bulk.buyer_id == b.id)
    if ack.enquiry_id:
        enq = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == ack.enquiry_id).first()
        b = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
        return bool(enq and b and enq.buyer_id == b.id)
    return False


@router.get("/api/acknowledgements/mine")
def my_acknowledgements(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(OrderAcknowledgement).order_by(OrderAcknowledgement.created_at.desc()).limit(300).all()
    return [{"ack_code": a.ack_code, "version": a.version, "order_reference": a.payload.get("order_reference"),
             "product": a.payload.get("product"), "quantity": a.payload.get("quantity"), "total": a.payload.get("total"),
             "accepted_at": a.payload.get("accepted_at"), "enquiry_id": a.enquiry_id, "allocation_id": a.allocation_id,
             "download_path": f"/api/acknowledgements/{a.ack_code}/pdf"}
            for a in rows if _can_view(a, current_user, db)]


@router.get("/api/acknowledgements/{ack_code}/pdf")
def ack_pdf(ack_code: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ack = db.query(OrderAcknowledgement).filter(OrderAcknowledgement.ack_code == ack_code).first()
    if not ack or not _can_view(ack, current_user, db):
        raise HTTPException(status_code=404, detail="Acknowledgement not found.")
    return FileResponse(ack.pdf_path, media_type="application/pdf", filename=f"{ack_code}.pdf")


@router.get("/api/acknowledgements/verify/{ack_code}")
def ack_verify(ack_code: str, db: Session = Depends(get_db)):
    """Public verification: confirms authenticity without exposing prices or contact details."""
    ack = db.query(OrderAcknowledgement).filter(OrderAcknowledgement.ack_code == ack_code).first()
    if not ack:
        return {"valid": False}
    latest = db.query(OrderAcknowledgement).filter(
        OrderAcknowledgement.enquiry_id == ack.enquiry_id, OrderAcknowledgement.order_id == ack.order_id,
        OrderAcknowledgement.allocation_id == ack.allocation_id,
    ).order_by(OrderAcknowledgement.version.desc()).first()
    return {"valid": True, "ack_code": ack.ack_code, "version": ack.version, "is_latest_version": latest.id == ack.id,
            "order_reference": ack.payload.get("order_reference"), "accepted_at": ack.payload.get("accepted_at"),
            "content_hash": ack.content_hash}
