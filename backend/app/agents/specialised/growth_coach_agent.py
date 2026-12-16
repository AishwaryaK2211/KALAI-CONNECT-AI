"""Agent 9: GrowthCoachAgent — Private artisan business advisor strictly grounded in permitted DB records."""

from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse, GrowthCoachOutput
from app.models.models import (
    ArtisanProfile,
    BuyerEnquiry,
    EarningsLedger,
    OrderAllocation,
    Product,
    User,
)
from app.services.allocation_engine import get_artisan_open_capacity
from app.services.gemini_service import gemini_adapter


class GrowthCoachAgent(BaseAgent):
    name = "growth_coach"
    description = (
        "Provides private business, pricing, enquiry, capacity, and export-readiness mentoring strictly grounded "
        "in the authenticated artisan's real database metrics."
    )
    allowed_roles = ("artisan", "cooperative", "admin")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        lang = request.language_preference or inp.get("language", "ta")
        question = (inp.get("question") or request.task_description or "").strip()
        if not question:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="needs_clarification",
                missing_info=["Please ask a question for your Growth Coach."],
            )

        requested_artisan_id = inp.get("artisan_id")
        if user.role == "artisan":
            artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
            if not artisan:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=["Artisan profile not found for authenticated user."],
                )
            if requested_artisan_id and int(requested_artisan_id) != artisan.id:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="permission_denied",
                    errors=["Growth Coach data is private; artisans cannot query another artisan's analytics."],
                )
        else:
            q = db.query(ArtisanProfile)
            artisan = q.filter(ArtisanProfile.id == int(requested_artisan_id)).first() if requested_artisan_id else q.first()
            if not artisan:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=["No matching artisan profile found."],
                )

        # Read real DB metrics strictly belonging to `artisan.id`
        products = db.query(Product).filter(Product.artisan_id == artisan.id).all()
        published_count = sum(1 for p in products if p.status == "published" and p.artisan_approved)
        draft_count = len(products) - published_count

        enquiries = db.query(BuyerEnquiry).filter(BuyerEnquiry.artisan_id == artisan.id).all()
        pending_enq = [e for e in enquiries if e.status == "pending"]

        allocs = db.query(OrderAllocation).filter(OrderAllocation.artisan_id == artisan.id).all()
        proposed_allocs = [a for a in allocs if a.artisan_decision == "proposed"]
        accepted_allocs = [a for a in allocs if a.artisan_decision == "accepted"]

        ledger_rows = db.query(EarningsLedger).filter(EarningsLedger.artisan_id == artisan.id).all()
        received_net = round(sum(l.net_earnings for l in ledger_rows if l.payment_status == "received"), 2)
        pending_net = round(sum(l.net_earnings for l in ledger_rows if l.payment_status in ("confirmed", "pending", "quoted")), 2)

        open_30d, reserved_30d, mat_ready = get_artisan_open_capacity(
            db, artisan, date.today() + timedelta(days=30), artisan.primary_craft
        )

        grounded_metrics = {
            "artisan_name": artisan.display_name,
            "primary_craft": artisan.primary_craft,
            "verification_status": artisan.verification_status,
            "weekly_capacity_units": artisan.weekly_capacity_units,
            "open_30d_capacity_units": open_30d,
            "reserved_30d_units": reserved_30d,
            "materials_ready": mat_ready,
            "total_products": len(products),
            "published_products": published_count,
            "draft_products": draft_count,
            "total_enquiries": len(enquiries),
            "pending_enquiries": len(pending_enq),
            "proposed_bulk_allocations": len(proposed_allocs),
            "accepted_bulk_allocations": len(accepted_allocs),
            "received_net_earnings_inr": received_net,
            "pending_net_earnings_inr": pending_net,
        }

        system_instruction = (
            "You are Agent 9 (GrowthCoachAgent), a respectful Indian artisan business advisor in KALAI. "
            "Ground EVERY sentence in the verified database metrics provided. NEVER invent sales figures, counts, or promises. "
            "Respond in English AND Tamil (plus localized language if different). "
            "Return JSON matching: answer_en, answer_ta, answer_localized, recommended_next_steps (list of strings)."
        )
        validated, telemetry = gemini_adapter.generate_validated(
            schema=GrowthCoachOutput,
            system_instruction=system_instruction,
            user_prompt=(
                f"Preferred language: {lang}\n"
                f"Artisan verified database snapshot: {grounded_metrics}\n"
                f"Question: {question}"
            ),
        )

        if validated:
            out = validated.model_dump()
        else:
            next_steps = []
            if draft_count > 0:
                next_steps.append(f"Review and publish your {draft_count} draft product listing(s) so wholesale buyers can discover them.")
            if pending_enq:
                next_steps.append(f"Respond to {len(pending_enq)} pending buyer enquiry/enquiries using Profit Guardian checks.")
            if proposed_allocs:
                next_steps.append(f"Inspect {len(proposed_allocs)} cooperative bulk allocation offer(s) against your {open_30d} open 30-day units.")
            if not next_steps:
                next_steps.append("Keep your weekly Capacity Calendar updated so bulk matches stay accurate.")

            out = {
                "answer_en": (
                    f"{artisan.display_name}, based on your verified account records: you have {published_count} published product(s) "
                    f"({draft_count} draft), {len(pending_enq)} pending buyer enquiry/enquiries, {len(proposed_allocs)} proposed bulk allocation(s), "
                    f"{open_30d} open units of 30-day capacity, and ₹{received_net:,.0f} received net earnings (₹{pending_net:,.0f} pending). "
                    f"Recommended focus: {next_steps[0]}"
                ),
                "answer_ta": (
                    f"{artisan.display_name}, உங்கள் பதிவுகளின் அடிப்படையில்: {published_count} வெளியிடப்பட்ட பொருட்கள் "
                    f"({draft_count} வரைவு), {len(pending_enq)} நிலுவை வாங்குபவர் விசாரணைகள், {open_30d} யூனிட் திறன், "
                    f"மற்றும் ₹{received_net:,.0f} நிகர வருமானம் (₹{pending_net:,.0f} நிலுவை) உள்ளது. "
                    f"அடுத்த நடவடிக்கை: லாபப் பாதுகாப்பு சரிபார்ப்புடன் வாங்குபவர்களுக்கு பதிலளிக்கவும்."
                ),
                "answer_localized": None,
                "recommended_next_steps": next_steps,
            }

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                **out,
                "context_snapshot": grounded_metrics,
            },
            confidence_or_validation={"private_rbac_enforced": True, "grounded_in_db": True},
            human_approval_required=False,
            ai_telemetry=telemetry,
        )
