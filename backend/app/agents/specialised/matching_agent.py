"""Agent 5: MatchingAgent — Explainable buyer-to-artisan and product matching from real DB records."""

from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse
from app.models.models import ArtisanProfile, Product, User
from app.services.allocation_engine import get_artisan_open_capacity
from app.services.confidence_engine import compute_promise_confidence
from app.services.gemini_service import gemini_adapter


class MatchingAgent(BaseAgent):
    name = "matching_agent"
    description = "Matches buyers and bulk requirements with real artisan profiles & published products using skill, budget, capacity, and deadline scoring."
    allowed_roles = ("buyer", "artisan", "cooperative", "admin")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        craft_cat = (inp.get("craft_category") or inp.get("query") or "").strip()
        qty = max(1, int(inp.get("quantity", 50)))
        budget = float(inp.get("budget_per_unit", 1200.0))
        location = (inp.get("location") or "").strip()
        deadline_raw = inp.get("target_deadline")
        if isinstance(deadline_raw, date):
            deadline = deadline_raw
        elif isinstance(deadline_raw, str) and deadline_raw:
            deadline = date.fromisoformat(deadline_raw[:10])
        else:
            deadline = date.today() + timedelta(days=30)

        artisans = db.query(ArtisanProfile).all()
        products = db.query(Product).filter(Product.status == "published", Product.artisan_approved.is_(True)).all()

        matched_artisans = []
        cat_l = craft_cat.lower()
        for art in artisans:
            skills_text = " ".join([art.primary_craft] + (art.craft_skills or [])).lower()
            skill_score = 45 if (not cat_l or cat_l in skills_text or any(w in skills_text for w in cat_l.split())) else 18

            open_units, reserved_units, mat_ready = get_artisan_open_capacity(db, art, deadline, craft_cat or art.primary_craft)
            conf = compute_promise_confidence(
                requested_quantity=qty,
                weekly_capacity=art.weekly_capacity_units,
                currently_reserved_units=reserved_units,
                target_deadline=deadline,
                materials_ready=mat_ready,
                on_time_rate=art.on_time_completion_rate,
            )
            loc_score = 15 if (location and location.lower() in f"{art.village} {art.district} {art.state}".lower()) else 8
            verif_score = 15 if art.verification_status == "verified" else 5
            total_score = min(99, skill_score + verif_score + loc_score + int(conf.score * 0.25))

            reasons = [
                f"Craft skill match: {art.primary_craft} ({art.years_experience} yrs exp)",
                f"Open capacity: {open_units} units before {deadline.isoformat()}",
                f"Delivery confidence: {conf.level} ({conf.score}/100)",
                f"Origin: {art.village}, {art.district}",
            ]
            if art.verification_status == "verified":
                reasons.append("Verified artisan profile")

            matched_artisans.append({
                "artisan_id": art.id,
                "display_name": art.display_name,
                "village": art.village,
                "district": art.district,
                "primary_craft": art.primary_craft,
                "verification_status": art.verification_status,
                "weekly_capacity_units": art.weekly_capacity_units,
                "open_window_capacity": open_units,
                "match_score": total_score,
                "promise_confidence": conf.to_dict(),
                "reasons": reasons,
            })

        matched_artisans.sort(key=lambda m: m["match_score"], reverse=True)

        matched_products = []
        for p in products:
            hay = f"{p.title_en} {p.category} {p.craft_technique} {' '.join(p.materials_declared or [])}".lower()
            if (not cat_l or cat_l in hay or any(w in hay for w in cat_l.split())) and p.selling_price <= budget * 1.35:
                matched_products.append({
                    "product_id": p.id,
                    "title_en": p.title_en,
                    "category": p.category,
                    "selling_price": p.selling_price,
                    "artisan_id": p.artisan_id,
                })

        summary = None
        telemetry = {"provider": "deterministic_matching_engine"}
        if inp.get("include_ai_summary") and matched_artisans:
            ai_json, telemetry = gemini_adapter.generate_structured(
                system_instruction=(
                    "You are Agent 5 (MatchingAgent). Summarize why these top real artisans match the buyer request. "
                    "Do NOT invent any artisans or statistics not in the input. Return JSON: {summary_en, summary_localized}."
                ),
                user_prompt=f"Query: {craft_cat}, Qty: {qty}, Budget: ₹{budget}, Top matches: {matched_artisans[:3]}",
            )
            summary = ai_json

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                "matched_artisans": matched_artisans,
                "matched_products": matched_products,
                "ai_match_summary": summary,
            },
            confidence_or_validation={"real_db_records_only": True, "count": len(matched_artisans)},
            ai_telemetry=telemetry,
        )
