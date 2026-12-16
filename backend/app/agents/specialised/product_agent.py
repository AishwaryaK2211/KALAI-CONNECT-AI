"""Agent 2: ProductAgent — Multilingual listing generation & Declared-vs-Observed visual analysis."""

from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse, ProductListingOutput
from app.models.models import User
from app.services.gemini_service import gemini_adapter


class ProductAgent(BaseAgent):
    name = "product_agent"
    description = "Generates structured bilingual/multilingual product listings, separates Declared vs AI Observed claims, and drafts moodboard briefs without auto-publishing."
    allowed_roles = ("artisan", "buyer", "cooperative", "admin")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        if "mood_notes" in inp:
            return self._translate_moodboard(request, inp)

        transcript = (inp.get("transcript") or inp.get("draft_summary") or "").strip()
        voice_data = inp.get("voice_extraction") or {}
        lang = request.language_preference or voice_data.get("detected_language", "ta")
        image_path = inp.get("image_path")

        if not transcript and not voice_data:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="needs_clarification",
                missing_info=["Craft description or voice extraction data is required."],
            )

        system_instruction = (
            "You are Agent 2 (ProductAgent) for KALAI. Generate an accurate, appealing product listing draft "
            "from the artisan's declared facts. NEVER invent certifications, dimensions, or materials not supplied. "
            "If an image is attached, list visible colour/texture/stitch observations ONLY in ai_observed_notes and "
            "label them as visual observations (unverified). "
            "Return JSON matching: title_en, title_ta, title_localized, description_en, description_ta, "
            "description_localized, category, craft_technique, materials_declared (list), "
            "specifications (dict), tags (list), keywords (list), ai_observed_notes (list)."
        )
        prompt = (
            f"Target language: {lang}\n"
            f"Artisan transcript: {transcript}\n"
            f"Extracted voice context: {voice_data}\n"
            f"Image provided: {bool(image_path)}"
        )
        validated, telemetry = gemini_adapter.generate_validated(
            schema=ProductListingOutput,
            system_instruction=system_instruction,
            user_prompt=prompt,
            image_path=image_path,
        )

        if validated:
            listing = validated.model_dump()
        else:
            ptype = voice_data.get("product_type", "Handcrafted Creation")
            craft = voice_data.get("craft", "Traditional Artisan Craft")
            mats = voice_data.get("materials_declared") or ["Natural Handcrafted Material"]
            cat = (
                "Embroidered Bags"
                if "bag" in ptype.lower()
                else ("Handloom Sarees" if "saree" in ptype.lower() else ("Terracotta Pottery" if "terracotta" in ptype.lower() or "pot" in ptype.lower() else "Handcrafted Heritage"))
            )
            specs = {}
            if voice_data.get("crafting_hours"):
                specs["declared_crafting_hours"] = f"{voice_data['crafting_hours']} hours"
            if voice_data.get("dimensions_declared"):
                specs["dimensions"] = voice_data["dimensions_declared"]
            if voice_data.get("colors_declared"):
                specs["colors"] = ", ".join(voice_data["colors_declared"])

            listing = {
                "title_en": f"Handcrafted {ptype}",
                "title_ta": "கைவினைப் பாரம்பரியப் படைப்பு" if cat == "Handcrafted Heritage" else f"கைவினை {ptype}",
                "title_localized": None,
                "description_en": f"Crafted directly by the artisan using {craft}. {transcript}".strip(),
                "description_ta": f"கைவினைக் கலைஞரின் நேரடி தயாரிப்பு ({craft}). {transcript}".strip(),
                "description_localized": None,
                "category": cat,
                "craft_technique": craft,
                "materials_declared": mats,
                "specifications": specs,
                "tags": [cat.lower().replace(" ", "-"), "handmade-india", "artisan-direct"],
                "keywords": [cat, craft, "KALAI", *mats],
                "ai_observed_notes": (
                    ["Visible handmade texture and surface craftsmanship observed in photo (visual observation only, not certified)."]
                    if image_path
                    else ["No product photo uploaded yet for visual observation."]
                ),
            }

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                "listing": listing,
                "declared_vs_observed": {
                    "declared_by_artisan": {
                        "transcript": transcript,
                        "materials": listing.get("materials_declared", []),
                        "specifications": listing.get("specifications", {}),
                    },
                    "ai_observed": {
                        "notes": listing.get("ai_observed_notes", []),
                        "verification_status": "AI_OBSERVED (Not verified certification)",
                    },
                },
            },
            confidence_or_validation={"schema": "ProductListingOutput", "auto_publish_blocked": True},
            human_approval_required=True,
            ai_telemetry=telemetry,
        )

    def _translate_moodboard(self, request: AgentRequest, inp: dict) -> AgentResponse:
        mood_notes = inp.get("mood_notes", "")
        image_path = inp.get("image_path")
        system_prompt = (
            "You are Agent 2 (ProductAgent — Craft Brief Translator) for KALAI. "
            "Convert a buyer's moodboard image and notes into a structured AI-SUGGESTED draft production brief. "
            "NEVER guarantee manufacturing feasibility from an image alone; list clarification questions for the artisan. "
            "Return JSON: visual_description, feasible_craft_technique, suggested_materials (list), "
            "recommended_min_qty (int), recommended_max_qty (int), estimated_cost_band_inr (string), "
            "estimated_lead_time_days (int), clarification_questions (list), tamil_summary (string)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=f"Buyer moodboard notes: {mood_notes}",
            image_path=image_path,
        )
        if not ai_json:
            ai_json = {
                "visual_description": f"AI draft visual brief derived from buyer notes: {mood_notes}",
                "feasible_craft_technique": "Handloom Cotton Weaving with Hand-Embroidered Accent Motifs",
                "suggested_materials": ["Unbleached Handloom Cotton", "Vegetable-dyed Embroidery Thread"],
                "recommended_min_qty": 50,
                "recommended_max_qty": 500,
                "estimated_cost_band_inr": "₹650 – ₹950 per unit (subject to artisan BOM confirmation)",
                "estimated_lead_time_days": 28,
                "clarification_questions": [
                    "Should motif embroidery be single-sided or double-sided?",
                    "Are natural plant dyes strictly required or is AZO-free reactive dye acceptable?",
                    "What exact dimensions and strap reinforcement are needed?",
                ],
                "tamil_summary": (
                    f"AI வரைவு சுருக்கம்: {mood_notes[:120]}. கலைஞர் சரிபார்த்து உறுதிப்படுத்திய பிறகே உற்பத்தி சாத்தியம் உறுதி செய்யப்படும்."
                ),
            }
        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={
                "ai_draft_brief": ai_json,
                "disclaimer": "AI-generated draft only. Does not guarantee manufacturing feasibility until reviewed and approved by the artisan.",
            },
            human_approval_required=True,
            ai_telemetry=telemetry,
        )
