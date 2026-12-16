"""Agent 7: NegotiationAgent — Bilingual buyer-requirement translation, counter-offer guidance & negotiation prep."""

import re
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse, NegotiationAssistantOutput
from app.models.models import ArtisanProfile, BuyerEnquiry, BuyerProfile, Product, User
from app.services.gemini_service import gemini_adapter
from app.services.profit_engine import calculate_profit_guardian


class NegotiationAgent(BaseAgent):
    name = "negotiation_agent"
    description = (
        "Translates bulk requirements for artisans, analyses commercial offers against real production costs, "
        "and drafts respectful bilingual counter-offers without ever finalizing deals autonomously."
    )
    allowed_roles = ("artisan", "buyer", "cooperative", "admin")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        lang = request.language_preference or inp.get("language", "ta")

        # Mode A: Bulk requirement / buyer message translation into artisan-readable spec
        requirement_text = (inp.get("requirement_text") or inp.get("raw_prompt") or "").strip()
        if requirement_text and not inp.get("enquiry_id") and inp.get("offered_price") is None:
            return self._translate_requirement(request, requirement_text, lang)

        # Mode B: Commercial offer / counter-offer preparation
        enquiry_id = inp.get("enquiry_id")
        product = None
        enquiry = None
        if enquiry_id:
            enquiry = db.query(BuyerEnquiry).filter(BuyerEnquiry.id == int(enquiry_id)).first()
            if not enquiry:
                return AgentResponse(
                    request_id=request.request_id,
                    agent_name=self.name,
                    execution_status="failed",
                    errors=[f"Enquiry #{enquiry_id} not found."],
                )
            if user.role == "artisan":
                art = db.query(ArtisanProfile).filter(ArtisanProfile.user_id == user.id).first()
                if not art or enquiry.artisan_id != art.id:
                    return AgentResponse(
                        request_id=request.request_id,
                        agent_name=self.name,
                        execution_status="permission_denied",
                        errors=["You may only inspect negotiations for your own enquiries."],
                    )
            elif user.role == "buyer":
                buyer = db.query(BuyerProfile).filter(BuyerProfile.user_id == user.id).first()
                if not buyer or enquiry.buyer_id != buyer.id:
                    return AgentResponse(
                        request_id=request.request_id,
                        agent_name=self.name,
                        execution_status="permission_denied",
                        errors=["You may only inspect your own enquiries."],
                    )
            product = db.query(Product).filter(Product.id == enquiry.product_id).first()

        offered_price = inp.get("offered_price")
        if offered_price is None and enquiry is not None:
            offered_price = enquiry.offered_unit_price
        if offered_price is None:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="needs_clarification",
                missing_info=["Provide requirement_text to translate, or enquiry_id / offered_price to evaluate a commercial offer."],
                structured_output={"clarification_prompt": "Please share the buyer's requirement or offered unit price."},
            )

        qty = int(inp.get("quantity") or (enquiry.requested_quantity if enquiry else 1))
        mat_cost = float(inp.get("material_cost") if inp.get("material_cost") is not None else (product.material_cost if product else 0.0))
        lab_cost = float(inp.get("labour_cost") if inp.get("labour_cost") is not None else (product.labour_cost if product else 0.0))
        oth_cost = float(inp.get("other_cost") if inp.get("other_cost") is not None else (product.other_cost if product else 0.0))
        pkg_cost = float(inp.get("packaging_cost") if inp.get("packaging_cost") is not None else (product.packaging_cost if product else 0.0))
        shp_cost = float(inp.get("shipping_cost") if inp.get("shipping_cost") is not None else (product.shipping_cost if product else 0.0))
        est_hours = float(inp.get("estimated_hours") if inp.get("estimated_hours") is not None else (product.estimated_hours if product else 5.0))

        assessment = calculate_profit_guardian(
            material_cost=mat_cost,
            labour_cost=lab_cost,
            other_cost=oth_cost,
            packaging_cost=pkg_cost,
            shipping_cost=shp_cost,
            offered_price=float(offered_price),
            quantity=qty,
            estimated_hours=est_hours,
        ).to_dict()

        recommended_counter = assessment["suggested_min_price"] if assessment["warning_flag"] else float(offered_price)
        system_instruction = (
            "You are Agent 7 (NegotiationAgent) for KALAI. Help an artisan negotiate fairly with a buyer. "
            "Respect ALL deterministic figures (never alter cost, break-even, or suggested price). "
            "Never accept or finalize any deal. Return JSON matching: "
            "offer_assessment, recommended_counter_message_en, recommended_counter_message_localized, negotiation_summary."
        )
        prompt = (
            f"Target localized language: {lang}\n"
            f"Buyer offered: ₹{offered_price}/unit for {qty} units.\n"
            f"Buyer message: {enquiry.message_en if enquiry else inp.get('buyer_message', '')}\n"
            f"Deterministic Profit Assessment: {assessment}\n"
            f"Recommended counter unit price: ₹{recommended_counter}"
        )
        validated, telemetry = gemini_adapter.generate_validated(
            schema=NegotiationAssistantOutput,
            system_instruction=system_instruction,
            user_prompt=prompt,
        )

        if validated:
            draft = validated.model_dump()
        else:
            if assessment["status"] == "BELOW_COST":
                msg_en = (
                    f"Thank you for your interest in {qty} units. Because raw materials and artisan weaving costs alone are "
                    f"₹{assessment['unit_production_cost']:.0f}/unit, ₹{float(offered_price):.0f}/unit is below break-even. "
                    f"We can offer a fair craftsperson rate of ₹{recommended_counter:.0f}/unit."
                )
                msg_loc = (
                    f"உங்கள் {qty} யூனிட் ஆர்டருக்கு நன்றி. மூலப்பொருள் மற்றும் கைவினைக் கூலி மட்டுமே யூனிட்டுக்கு ₹{assessment['unit_production_cost']:.0f} ஆவதால் "
                    f"₹{float(offered_price):.0f} நஷ்டத்தைத் தரும். நியாயமான விலையாக யூனிட்டுக்கு ₹{recommended_counter:.0f} வழங்கலாம்."
                )
            elif assessment["status"] in ("BELOW_MIN_WAGE", "MARGINAL"):
                msg_en = (
                    f"Thank you for the bulk inquiry for {qty} units. At ₹{float(offered_price):.0f}/unit the artisan margin is very tight "
                    f"(₹{assessment['effective_hourly_earning']:.0f}/hr). Would you consider ₹{recommended_counter:.0f}/unit?"
                )
                msg_loc = (
                    f"உங்கள் {qty} யூனிட் தேவைக்கு நன்றி. ₹{float(offered_price):.0f} விலையில் கைவினைஞர் வருமானம் மிகக் குறைவு. "
                    f"யூனிட்டுக்கு ₹{recommended_counter:.0f} சாத்தியமா எனப் பார்க்கவும்."
                )
            else:
                msg_en = (
                    f"Thank you for your offer of ₹{float(offered_price):.0f}/unit for {qty} units. "
                    f"This meets fair artisan compensation (estimated net profit ₹{assessment['total_net_profit']:.0f}). Please confirm delivery timeline."
                )
                msg_loc = (
                    f"{qty} யூனிட்டுகளுக்கு ₹{float(offered_price):.0f} என்ற உங்கள் விலை நியாயமானதாக உள்ளது. "
                    f"டெலிவரி கால அட்டவணையை உறுதிப்படுத்திய பின் ஆர்டரை ஏற்கலாம்."
                )
            draft = {
                "offer_assessment": assessment["status"],
                "recommended_counter_message_en": msg_en,
                "recommended_counter_message_localized": msg_loc,
                "negotiation_summary": (
                    f"Offer ₹{float(offered_price):.0f} vs break-even ₹{assessment['break_even_selling_price']:.0f}; "
                    f"suggested minimum fair price ₹{assessment['suggested_min_price']:.0f}."
                ),
            }

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                **draft,
                "recommended_counter_unit_price": recommended_counter,
                "profit_assessment": assessment,
                "final_deal_locked": False,
            },
            confidence_or_validation={"human_approval_required": True, "financial_source": "deterministic_profit_engine"},
            human_approval_required=True,
            ai_telemetry=telemetry,
        )

    def _translate_requirement(self, request: AgentRequest, requirement_text: str, lang: str) -> AgentResponse:
        system_instruction = (
            "You are Agent 7 (NegotiationAgent) for KALAI. Translate a buyer requirement into clear structured specs "
            "AND a respectful artisan summary in Tamil (plus localized language requested). Never invent details not in text. "
            "Return JSON: title, craft_category, materials (list), customization_level ('standard'|'moderate'|'bespoke'), "
            "quantity (int), budget_per_unit (float), delivery_location, days_to_deadline (int), translated_summary_ta, key_notes_en (list)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_instruction,
            user_prompt=f"Target language: {lang}\nBuyer Requirement:\n{requirement_text}",
        )

        if not ai_json:
            qty_m = re.search(r"(\d+)\s*(units?|pcs|pieces|bags|sarees|pots|lamps|diyas)?", requirement_text, re.I)
            price_m = re.search(r"(?:rs\.?|inr|₹)\s*(\d+(?:\.\d+)?)", requirement_text, re.I)
            qty = int(qty_m.group(1)) if qty_m else 100
            budget = float(price_m.group(1)) if price_m else 850.0
            rl = requirement_text.lower()
            craft_cat = "Terracotta" if any(w in rl for w in ["clay", "terracotta", "pot", "diya", "lamp"]) else "Handloom"
            if any(w in rl for w in ["bag", "tote", "cotton"]):
                craft_cat = "Cotton Bags & Embroidery"
            elif any(w in rl for w in ["saree", "silk"]):
                craft_cat = "Handloom Sarees"
            elif any(w in rl for w in ["wood", "carv"]):
                craft_cat = "Woodcraft"
            ai_json = {
                "title": requirement_text[:72].strip(),
                "craft_category": craft_cat,
                "materials": ["Organic Cotton"] if "cotton" in rl else ["Natural Raw Material"],
                "customization_level": "moderate" if any(w in rl for w in ["logo", "custom", "print", "color"]) else "standard",
                "quantity": qty,
                "budget_per_unit": budget,
                "delivery_location": "Chennai" if "chennai" in rl else ("Bengaluru" if "bengaluru" in rl or "bangalore" in rl else "India"),
                "days_to_deadline": 25,
                "translated_summary_ta": (
                    f"வாங்குபவர் தேவை: {qty} எண்ணிக்கையில் {craft_cat} பொருட்கள். "
                    f"ஒரு பொருளுக்கான இலக்கு விலை ₹{budget:.0f}. சம்மதித்தால் மட்டுமே ஆர்டரை ஏற்கவும்."
                ),
                "key_notes_en": [
                    f"Requested quantity: {qty} units",
                    f"Indicated target budget: ₹{budget:.0f}/unit",
                    "Review material & capacity feasibility before accepting",
                ],
            }

        days = int(ai_json.get("days_to_deadline") or 25)
        ai_json.setdefault("suggested_target_deadline", (date.today() + timedelta(days=days)).isoformat())
        summary_ta = ai_json.get("translated_summary_ta") or ai_json.get("tamil_summary") or ""
        ai_json["translated_summary_ta"] = summary_ta
        ai_json["tamil_summary"] = summary_ta
        ai_json["raw_prompt"] = requirement_text
        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output=ai_json,
            human_approval_required=True,
            ai_telemetry=telemetry,
        )
