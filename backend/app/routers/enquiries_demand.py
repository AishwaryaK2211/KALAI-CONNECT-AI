"""Buyer Enquiries, Profit Guardian Offer Assessment, Demand-First Studio, and Buyer Intent Matching."""

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.contracts import AgentRequest
from app.agents.orchestrator import orchestrator
from app.core.security import get_current_user, require_roles
from app.db.session import get_db
from app.models.models import (
    ArtisanProfile,
    BulkRequirement,
    BuyerEnquiry,
    BuyerProfile,
    DemandGroup,
    Product,
    User,
)
from app.schemas.schemas import EnquiryCreateRequest, EnquiryRespondRequest
from app.services.confidence_engine import compute_promise_confidence
from app.services.notification_service import send_notification
from app.services.profit_engine import calculate_profit_guardian

router = APIRouter(tags=["Enquiries, Demand & Matching"])


def _buyer_trust_indicator(buyer: BuyerProfile) -> dict:
    """Transparent, non-black-box buyer profile completeness indicator."""
    if buyer.gst_verified and buyer.repeat_orders_count >= 2:
        label = "Verified Repeat Buyer"
        level = "HIGH"
    elif buyer.gst_verified or buyer.website_url:
        label = "Profile Verified — Standard Advance Recommended"
        level = "MEDIUM"
    else:
        label = "New Buyer — Verify Advance Terms Before Dispatch"
        level = "NEW"
    return {
        "level": level,
        "label": label,
        "gst_verified": buyer.gst_verified,
        "repeat_orders_count": buyer.repeat_orders_count,
        "city": buyer.city,
    }


@router.post("/api/enquiries", status_code=status.HTTP_201_CREATED)
def create_enquiry(
    req: EnquiryCreateRequest,
    current_user: User = Depends(require_roles("buyer")),
    db: Session = Depends(get_db),
):
    buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
    product = db.query(Product).filter(Product.id == req.product_id).first()
    if not buyer or not product:
        raise HTTPException(status_code=404, detail="Buyer or product not found.")
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == product.artisan_id).first()
    if not artisan:
        raise HTTPException(status_code=404, detail="Artisan not found.")

    profit = calculate_profit_guardian(
        material_cost=product.material_cost,
        labour_cost=product.labour_cost,
        other_cost=product.other_cost,
        packaging_cost=product.packaging_cost,
        shipping_cost=product.shipping_cost,
        offered_price=req.offered_unit_price,
        quantity=req.requested_quantity,
        estimated_hours=product.estimated_hours,
        declared_min_hourly_wage=artisan.declared_min_hourly_wage,
    )

    enq = BuyerEnquiry(
        product_id=product.id,
        buyer_id=buyer.id,
        artisan_id=artisan.id,
        requested_quantity=req.requested_quantity,
        offered_unit_price=req.offered_unit_price,
        target_deadline=req.target_deadline,
        message_en=req.message_en,
        message_ta=f"வாங்குபவர் விசாரணை ({buyer.organization_name}): {req.requested_quantity} யூனிட்கள், விலை ₹{req.offered_unit_price:.0f}",
        status="pending",
        profit_assessment=profit.to_dict(),
    )
    db.add(enq)
    db.flush()

    # Aggregate into DemandGroup (clearly distinguished from confirmed orders!)
    dg = db.query(DemandGroup).filter(DemandGroup.product_id == product.id, DemandGroup.status == "aggregating").first()
    if not dg:
        dg = DemandGroup(
            product_id=product.id,
            artisan_id=artisan.id,
            title=f"Sample Demand Pool: {product.title_en}",
            interested_buyers_count=1,
            total_requested_qty=req.requested_quantity,
            average_target_price=req.offered_unit_price,
            earliest_deadline=req.target_deadline,
            is_confirmed_order=False,
            ai_summary="Aggregated buyer interest (Potential Demand — not yet confirmed orders).",
        )
        db.add(dg)
    else:
        prev_total_val = dg.average_target_price * dg.interested_buyers_count
        dg.interested_buyers_count += 1
        dg.total_requested_qty += req.requested_quantity
        dg.average_target_price = round((prev_total_val + req.offered_unit_price) / dg.interested_buyers_count, 2)
        if req.target_deadline and (not dg.earliest_deadline or req.target_deadline < dg.earliest_deadline):
            dg.earliest_deadline = req.target_deadline

    send_notification(
        db,
        user_id=artisan.user_id,
        title_en=f"New Buyer Enquiry from {buyer.organization_name}",
        title_ta=f"{buyer.organization_name} இடமிருந்து புதிய விசாரணை",
        body_en=f"{req.requested_quantity} units @ ₹{req.offered_unit_price:.0f}/unit ({profit.status}).",
        body_ta=f"{req.requested_quantity} யூனிட்கள் @ ₹{req.offered_unit_price:.0f}/யூனிட் ({profit.status}).",
        category="enquiry",
        link_path="/artisan/enquiries",
    )
    db.commit()
    return {"id": enq.id, "status": enq.status, "profit_assessment": enq.profit_assessment}


@router.get("/api/enquiries")
def list_enquiries(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        rows = db.query(BuyerEnquiry).filter(BuyerEnquiry.artisan_id == artisan.id).order_by(BuyerEnquiry.created_at.desc()).all() if artisan else []
    elif current_user.role == "buyer":
        buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == current_user.id).first()
        rows = db.query(BuyerEnquiry).filter(BuyerEnquiry.buyer_id == buyer.id).order_by(BuyerEnquiry.created_at.desc()).all() if buyer else []
    else:
        rows = db.query(BuyerEnquiry).order_by(BuyerEnquiry.created_at.desc()).all()

    out = []
    for r in rows:
        product = db.query(Product).filter(Product.id == r.product_id).first()
        buyer = db.query(BuyerProfile).filter(BuyerProfile.id == r.buyer_id).first()
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.id == r.artisan_id).first()
        out.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_title": product.title_en if product else "Product",
            "buyer_name": buyer.organization_name if buyer else "Buyer",
            "buyer_trust": _buyer_trust_indicator(buyer) if buyer else None,
            "artisan_name": artisan.display_name if artisan else "Artisan",
            "requested_quantity": r.requested_quantity,
            "offered_unit_price": r.offered_unit_price,
            "target_deadline": r.target_deadline.isoformat() if r.target_deadline else None,
            "message_en": r.message_en,
            "message_ta": r.message_ta,
            "status": r.status,
            "artisan_reply": r.artisan_reply,
            "profit_assessment": r.profit_assessment,
            "created_at": r.created_at.isoformat(),
        })
    return out


@router.post("/api/enquiries/{enquiry_id}/respond")
def respond_to_enquiry(
    enquiry_id: int,
    req: EnquiryRespondRequest,
    current_user: User = Depends(require_roles("artisan")),
    db: Session = Depends(get_db),
):
    artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
    enq = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == enquiry_id).first()
    if not enq or not artisan or enq.artisan_id != artisan.id:
        raise HTTPException(status_code=404, detail="Enquiry not found.")

    status_map = {"accept": "accepted", "counter": "countered", "decline": "declined"}
    enq.status = status_map[req.action]
    enq.artisan_reply = req.reply_message
    if req.counter_price:
        enq.offered_unit_price = req.counter_price

    buyer = db.query(BuyerProfile).filter(BuyerProfile.id == enq.buyer_id).first()
    if buyer:
        send_notification(
            db,
            user_id=buyer.user_id,
            title_en=f"Artisan {artisan.display_name} {enq.status} your enquiry",
            body_en=req.reply_message,
            category="enquiry_response",
            link_path="/buyer/enquiries",
        )
    db.commit()
    result = {"id": enq.id, "status": enq.status, "artisan_reply": enq.artisan_reply}
    if enq.status == "accepted":
        from app.routers.rescue_ack import ack_for_enquiry

        try:
            result["acknowledgement"] = ack_for_enquiry(enq.id, current_user, db)
        except Exception as exc:  # acceptance stands; the PDF can be regenerated from the endpoint
            db.rollback()
            result["acknowledgement_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    return result


@router.get("/api/demand-groups")
def list_demand_groups(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(DemandGroup)
    if current_user.role == "artisan":
        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == current_user.id).first()
        q = q.filter(DemandGroup.artisan_id == artisan.id) if artisan else q.filter(False)
    rows = q.order_by(DemandGroup.updated_at.desc()).all()
    return [
        {
            "id": d.id,
            "product_id": d.product_id,
            "title": d.title,
            "interested_buyers_count": d.interested_buyers_count,
            "total_requested_qty": d.total_requested_qty,
            "average_target_price": d.average_target_price,
            "earliest_deadline": d.earliest_deadline.isoformat() if d.earliest_deadline else None,
            "is_confirmed_order": d.is_confirmed_order,
            "status": d.status,
            "ai_summary": d.ai_summary,
        }
        for d in rows
    ]


@router.get("/api/enquiries/{enquiry_id}/negotiation-assist")
def get_enquiry_negotiation_assist(
    enquiry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run NegotiationAgent + Profit Guardian to prepare fair counter-offer guidance without auto-accepting."""
    res = orchestrator.run_agent(
        db,
        current_user,
        "negotiation_agent",
        {"enquiry_id": enquiry_id},
        task_description=f"Evaluate buyer enquiry #{enquiry_id} and draft negotiation guidance",
        language_preference=current_user.preferred_language or "ta",
        workflow_name="NEGOTIATION_ASSIST",
    )
    if res.execution_status == "permission_denied":
        raise HTTPException(status_code=403, detail=res.errors[0] if res.errors else "Permission denied.")
    if res.execution_status == "failed":
        raise HTTPException(status_code=404, detail=res.errors[0] if res.errors else "Enquiry not found.")
    return res.model_dump()


@router.get("/api/demand-groups/agent-summary")
def demand_agent_summary(
    product_id: int | None = None,
    craft_category: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate potential demand separately from confirmed orders via DemandAgent."""
    res = orchestrator.run_agent(
        db,
        current_user,
        "demand_agent",
        {"product_id": product_id, "craft_category": craft_category},
        task_description="Inspect potential demand pools separated from confirmed orders",
        language_preference=current_user.preferred_language or "en",
        workflow_name="DEMAND_AGGREGATION",
    )
    return res.model_dump()


@router.get("/api/matching/recommendations")
def buyer_intent_matching(
    craft_category: str = "",
    quantity: int = 100,
    budget_per_unit: float = 900.0,
    target_deadline: date | None = None,
    location: str = "",
    db: Session = Depends(get_db),
):
    """Explainable Buyer Intent Matching powered by MatchingAgent across real artisans & capacity."""
    public_buyer_ctx = User(id=0, email="public-discovery@kalai.local", password_hash="", full_name="Discovery", role="buyer")
    resp = orchestrator.registry["matching_agent"].execute(
        db,
        public_buyer_ctx,
        AgentRequest(
            user_id=0,
            user_role="buyer",
            agent_name="matching_agent",
            task_description="Explainable buyer-to-artisan matching",
            structured_input={
                "craft_category": craft_category,
                "quantity": quantity,
                "budget_per_unit": budget_per_unit,
                "target_deadline": target_deadline.isoformat() if target_deadline else None,
                "location": location,
            },
        ),
    )
    return resp.structured_output.get("matched_artisans", [])
