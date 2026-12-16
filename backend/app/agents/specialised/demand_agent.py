"""Agent 8: DemandAgent — Aggregates compatible buyer enquiries into potential demand pools without conflating with confirmed orders."""

from datetime import date
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse
from app.models.models import ArtisanProfile, BuyerEnquiry, DemandGroup, Order, OrderAllocation, Product, User
from app.services.allocation_engine import get_artisan_open_capacity


class DemandAgent(BaseAgent):
    name = "demand_agent"
    description = (
        "Groups compatible buyer inquiries and tracks collective potential demand separately from confirmed orders. "
        "Flags MOQ thresholds and cooperative pooling opportunities for human review."
    )
    allowed_roles = ("artisan", "cooperative", "admin", "buyer")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        product_id = inp.get("product_id")
        artisan_id = inp.get("artisan_id")
        craft_category = (inp.get("craft_category") or "").strip().lower()
        moq_threshold = max(1, int(inp.get("moq_threshold", 100)))

        # Role-based scoping for artisan callers
        caller_artisan = None
        if user.role == "artisan":
            caller_artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
            if caller_artisan:
                if artisan_id and int(artisan_id) != caller_artisan.id:
                    return AgentResponse(
                        request_id=request.request_id,
                        agent_name=self.name,
                        execution_status="permission_denied",
                        errors=["Artisans may only inspect demand pools for their own profile."],
                    )
                artisan_id = caller_artisan.id

        enq_q = db.query(BuyerEnquiry).filter(BuyerEnquiry.status.in_(["pending", "countered"]))
        if product_id:
            enq_q = enq_q.filter(BuyerEnquiry.product_id == int(product_id))
        if artisan_id:
            enq_q = enq_q.filter(BuyerEnquiry.artisan_id == int(artisan_id))

        open_enquiries = enq_q.all()
        if craft_category:
            matching_product_ids = {
                p.id
                for p in db.query(Product).all()
                if craft_category in f"{p.category} {p.craft_technique} {p.title_en}".lower()
            }
            open_enquiries = [e for e in open_enquiries if e.product_id in matching_product_ids]

        # Compute STRICTLY separated Potential Demand vs Confirmed Orders
        potential_qty = sum(e.requested_quantity for e in open_enquiries)
        distinct_buyers = len({e.buyer_id for e in open_enquiries})
        avg_target_price = (
            round(sum(e.offered_unit_price * e.requested_quantity for e in open_enquiries) / potential_qty, 2)
            if potential_qty > 0
            else 0.0
        )
        deadlines = [e.target_deadline for e in open_enquiries if e.target_deadline is not None]
        earliest_deadline = min(deadlines) if deadlines else None

        # Existing DemandGroup records (non-confirmed pools)
        dg_q = db.query(DemandGroup).filter(DemandGroup.is_confirmed_order.is_(False))
        if product_id:
            dg_q = dg_q.filter(DemandGroup.product_id == int(product_id))
        if artisan_id:
            dg_q = dg_q.filter(DemandGroup.artisan_id == int(artisan_id))
        demand_groups = dg_q.all()

        # Confirmed orders total (strictly separated)
        if artisan_id:
            confirmed_allocs = (
                db.query(OrderAllocation)
                .filter(OrderAllocation.artisan_id == int(artisan_id), OrderAllocation.artisan_decision == "accepted")
                .all()
            )
            confirmed_orders_qty = sum(a.accepted_quantity for a in confirmed_allocs)
            confirmed_orders_count = len(confirmed_allocs)
        else:
            confirmed_orders = (
                db.query(Order)
                .filter(Order.status.in_(["confirmed", "in_production", "ready_dispatch", "dispatched", "delivered", "completed"]))
                .all()
            )
            confirmed_orders_qty = sum(o.quantity for o in confirmed_orders)
            confirmed_orders_count = len(confirmed_orders)

        pool_capacity_note = "Insufficient cluster context for capacity comparison."
        recommend_coop_split = False
        if artisan_id:
            art = caller_artisan or db.query(ArtisanProfile).filter(ArtisanProfile.id == int(artisan_id)).first()
            if art:
                check_deadline = earliest_deadline or date.today().replace(day=min(28, date.today().day))
                open_cap, _, _ = get_artisan_open_capacity(db, art, earliest_deadline or date.today(), art.primary_craft)
                if potential_qty > open_cap:
                    recommend_coop_split = True
                    pool_capacity_note = (
                        f"Pooled potential demand ({potential_qty} units) exceeds single-artisan open capacity ({open_cap} units); "
                        "cooperative shared fulfillment is recommended."
                    )
                else:
                    pool_capacity_note = f"Open capacity ({open_cap} units) can absorb current potential demand ({potential_qty} units)."

        # Group breakdown by product_id
        by_product: dict[int, dict] = {}
        for e in open_enquiries:
            bucket = by_product.setdefault(
                e.product_id,
                {"product_id": e.product_id, "enquiry_count": 0, "total_potential_qty": 0, "buyer_quantities": []},
            )
            bucket["enquiry_count"] += 1
            bucket["total_potential_qty"] += e.requested_quantity
            bucket["buyer_quantities"].append(e.requested_quantity)

        threshold_met = potential_qty >= moq_threshold

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                "potential_demand": {
                    "is_confirmed_order": False,
                    "enquiries_count": len(open_enquiries),
                    "distinct_buyers_count": distinct_buyers,
                    "total_potential_qty": potential_qty,
                    "average_target_price": avg_target_price,
                    "earliest_deadline": earliest_deadline.isoformat() if earliest_deadline else None,
                    "threshold_met": threshold_met,
                    "moq_threshold": moq_threshold,
                    "by_product": list(by_product.values()),
                    "saved_demand_groups": [
                        {
                            "id": dg.id,
                            "title": dg.title,
                            "total_requested_qty": dg.total_requested_qty,
                            "interested_buyers_count": dg.interested_buyers_count,
                            "status": dg.status,
                            "is_confirmed_order": dg.is_confirmed_order,
                        }
                        for dg in demand_groups
                    ],
                },
                "confirmed_orders": {
                    "is_confirmed_order": True,
                    "confirmed_count": confirmed_orders_count,
                    "confirmed_qty": confirmed_orders_qty,
                },
                "recommend_cooperative_pooling": recommend_coop_split,
                "capacity_note": pool_capacity_note,
            },
            confidence_or_validation={"potential_vs_confirmed_separated": True},
            human_approval_required=threshold_met,
            ai_telemetry={"provider": "deterministic_demand_aggregator"},
        )
