"""Agent 6: CollaborationAgent — Multi-artisan bulk capacity splitting & deadline safety."""

from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse
from app.models.models import ArtisanProfile, BulkRequirement, BuyerProfile, OrderAllocation, User
from app.services.allocation_engine import get_artisan_open_capacity, propose_bulk_allocations
from app.services.confidence_engine import compute_promise_confidence


class CollaborationAgent(BaseAgent):
    name = "collaboration_agent"
    description = (
        "Coordinates collective production across multiple artisans for bulk orders using real capacity calendars. "
        "Detects shortfalls and deadline risks; requires individual artisan approval before locking capacity."
    )
    allowed_roles = ("cooperative", "artisan", "admin", "buyer")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        bulk_req_id = inp.get("bulk_requirement_id")

        if bulk_req_id:
            bulk_req = db.query(BulkRequirement).filter(BulkRequirement.id == int(bulk_req_id)).first()
            if not bulk_req:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=[f"Bulk requirement #{bulk_req_id} not found."],
                )
            if user.role == "buyer":
                buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
                if not buyer or bulk_req.buyer_id != buyer.id:
                    return AgentResponse(
                        request_id=request.request_id,
                        agent_name=self.name,
                        execution_status="permission_denied",
                        errors=["Buyers may only plan collaboration for their own bulk requirements."],
                    )

            persist = bool(inp.get("persist", False) and user.role in ("cooperative", "admin"))
            plan = propose_bulk_allocations(db, bulk_req, persist=persist)

            existing_allocs = (
                db.query(OrderAllocation)
                .filter(OrderAllocation.bulk_requirement_id == bulk_req.id)
                .all()
            )
            decision_summary = {
                "proposed": sum(1 for a in existing_allocs if a.artisan_decision == "proposed"),
                "accepted": sum(1 for a in existing_allocs if a.artisan_decision == "accepted"),
                "declined": sum(1 for a in existing_allocs if a.artisan_decision == "declined"),
                "accepted_units": sum(a.accepted_quantity for a in existing_allocs if a.artisan_decision == "accepted"),
            }
            warnings = []
            if not plan["feasible"]:
                warnings.append(
                    f"Capacity shortfall of {plan['unallocated_shortfall']} units before {bulk_req.target_deadline.isoformat()}. "
                    "Consider extending deadline by 7-14 days or inviting more cluster artisans."
                )

            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="partial" if not plan["feasible"] else "success",
                structured_output={
                    **plan,
                    "persisted": persist,
                    "artisan_decision_summary": decision_summary,
                    "warnings": warnings,
                },
                confidence_or_validation={
                    "collective_execution": len(plan["proposals"]) > 1,
                    "artisans_count": len(plan["proposals"]),
                    "auto_committed": False,
                },
                missing_info=warnings,
                human_approval_required=True,
                ai_telemetry={"provider": "deterministic_allocation_engine"},
            )

        # Inline simulation mode (no DB mutation) when called directly or by Orchestrator before creation
        quantity = max(1, int(inp.get("quantity", 0) or 0))
        if quantity <= 0:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="needs_clarification",
                missing_info=["Supply bulk_requirement_id or target quantity to compute artisan collaboration split."],
                structured_output={"clarification_prompt": "How many total units are needed for collective production?"},
            )

        craft_cat = (inp.get("craft_category") or "Handloom").strip()
        budget_unit = float(inp.get("budget_per_unit") or 1000.0)
        deadline_raw = inp.get("target_deadline")
        if isinstance(deadline_raw, date):
            deadline = deadline_raw
        elif isinstance(deadline_raw, str) and deadline_raw:
            deadline = date.fromisoformat(deadline_raw[:10])
        else:
            deadline = date.today() + timedelta(days=30)

        artisans = db.query(ArtisanProfile).filter(ArtisanProfile.verification_status.in_(["verified", "pending"])).all()
        candidates = []
        cat_l = craft_cat.lower()
        for art in artisans:
            skills_text = " ".join([art.primary_craft] + (art.craft_skills or [])).lower()
            skill_fit = 1.0 if (cat_l in skills_text or any(w in skills_text for w in cat_l.split())) else 0.55
            open_units, reserved_units, mat_ready = get_artisan_open_capacity(db, art, deadline, craft_cat)
            if open_units <= 0:
                continue
            candidates.append({
                "artisan": art,
                "open_units": open_units,
                "reserved_units": reserved_units,
                "materials_ready": mat_ready,
                "score": round(skill_fit * 50 + min(30, open_units / max(1, quantity / 4) * 20), 1),
            })
        candidates.sort(key=lambda c: c["score"], reverse=True)

        remaining = quantity
        max_per_artisan = max(50, int(quantity * 0.4))
        proposals = []
        for c in candidates:
            if remaining <= 0:
                break
            art = c["artisan"]
            alloc_qty = min(remaining, c["open_units"], max_per_artisan)
            if alloc_qty <= 0:
                continue
            conf = compute_promise_confidence(
                requested_quantity=alloc_qty,
                weekly_capacity=art.weekly_capacity_units,
                currently_reserved_units=c["reserved_units"],
                target_deadline=deadline,
                materials_ready=c["materials_ready"],
                on_time_rate=art.on_time_completion_rate,
            )
            proposals.append({
                "artisan_id": art.id,
                "artisan_name": art.display_name,
                "village": art.village,
                "district": art.district,
                "proposed_quantity": alloc_qty,
                "open_capacity": c["open_units"],
                "unit_payout": round(budget_unit * 0.92, 2),
                "assigned_deadline": deadline.isoformat(),
                "promise_confidence_level": conf.level,
            })
            remaining -= alloc_qty

        allocated = sum(p["proposed_quantity"] for p in proposals)
        shortfall = max(0, quantity - allocated)
        warnings = []
        if shortfall > 0:
            warnings.append(f"Open cluster capacity covers {allocated}/{quantity} units; shortfall of {shortfall} units.")

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="partial" if shortfall > 0 else "success",
            structured_output={
                "requested_quantity": quantity,
                "allocated_quantity": allocated,
                "unallocated_shortfall": shortfall,
                "feasible": shortfall == 0,
                "persisted": False,
                "proposals": proposals,
                "warnings": warnings,
            },
            confidence_or_validation={"collective_execution": len(proposals) > 1, "auto_committed": False},
            missing_info=warnings,
            human_approval_required=True,
            ai_telemetry={"provider": "deterministic_allocation_engine"},
        )
