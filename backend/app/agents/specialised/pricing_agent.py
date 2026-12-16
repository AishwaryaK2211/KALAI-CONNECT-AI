"""Agent 4: PricingAgent — Deterministic Profit Guardian calculations + regional-language explanations."""

from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse, PricingExplanationOutput
from app.models.models import ArtisanProfile, User
from app.services.gemini_service import gemini_adapter
from app.services.profit_engine import calculate_profit_guardian


class PricingAgent(BaseAgent):
    name = "pricing_agent"
    description = "Performs deterministic production cost, profit/loss, break-even, and bulk pricing math via profit_engine, then explains results clearly in the user's language."
    allowed_roles = ("artisan", "cooperative", "admin", "buyer")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        lang = request.language_preference or "en"

        artisan = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first() if user.role == "artisan" else None
        min_wage = float(inp.get("declared_min_hourly_wage") or (artisan.declared_min_hourly_wage if artisan else 150.0))

        # Strictly deterministic Python calculation — Gemini NEVER computes or alters numbers
        assessment = calculate_profit_guardian(
            material_cost=float(inp.get("material_cost", 0.0)),
            labour_cost=float(inp.get("labour_cost", 0.0)),
            other_cost=float(inp.get("other_cost", 0.0)),
            packaging_cost=float(inp.get("packaging_cost", 0.0)),
            shipping_cost=float(inp.get("shipping_cost", 0.0)),
            platform_fee_pct=float(inp.get("platform_fee_pct", 0.05)),
            offered_price=float(inp["offered_price"]) if inp.get("offered_price") is not None else None,
            quantity=int(inp.get("quantity", 1)),
            estimated_hours=float(inp.get("estimated_hours", 5.0)),
            declared_min_hourly_wage=min_wage,
        )
        calc = assessment.to_dict()

        # Optional Gemini regional-language explanation over deterministic numbers
        telemetry = {"provider": "deterministic_profit_engine"}
        if lang not in ("en", "ta") or inp.get("request_ai_explanation", False):
            validated, telemetry = gemini_adapter.generate_validated(
                schema=PricingExplanationOutput,
                system_instruction=(
                    "You are Agent 4 (PricingAgent) for KALAI. Explain the ALREADY COMPUTED deterministic pricing "
                    "numbers below to an artisan in simple, respectful language. NEVER change or invent any numbers. "
                    "Return JSON: explanation_en, explanation_localized, actionable_guidance (list of strings)."
                ),
                user_prompt=f"Target language code: {lang}\nDeterministic calculation: {calc}",
            )
            if validated:
                calc["localized_guidance"] = validated.model_dump()

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output=calc,
            confidence_or_validation={"calculation_engine": "deterministic_python", "artisan_controls_final_price": True},
            human_approval_required=False,
            ai_telemetry=telemetry,
        )
