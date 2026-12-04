"""Central Orchestrator coordinating 9 Specialised Modular Agent Roles.

Architecture follows PPT Slide 6 & Research PDF Section 6:
One central orchestrator with modular tools, schema validation, role checks,
traceability logging, and a mandatory Human Approval Gate ("Artisan in Control").
"""

import re
from datetime import date, timedelta
from typing import Any, Optional
from sqlalchemy.orm import Session

from app.models.models import (
    ArtisanProfile,
    AuditLog,
    BulkRequirement,
    BuyerEnquiry,
    Order,
    Product,
    User,
)
from app.services.confidence_engine import compute_promise_confidence
from app.services.gemini_service import gemini_adapter
from app.services.profit_engine import calculate_profit_guardian


AGENT_ROLES = {
    "voice_agent": "Speech-to-structured-data conversion (Tamil & English) & Craft DNA extraction",
    "product_agent": "Bilingual listing creation & Declared-vs-Observed photo inspection",
    "passport_agent": "Craft Passport & claim-level evidence structuring",
    "pricing_agent": "Deterministic Profit Guardian explanations & cost-based pricing assistance",
    "matching_agent": "Explainable Buyer Intent Matching across craft, budget, capacity, and deadline",
    "collaboration_agent": "Capacity-aware multi-artisan order splitting & consolidated quotation",
    "negotiation_agent": "Offer analysis, polite bilingual counter-drafts & Buyer Requirement Translation",
    "demand_agent": "Aggregates sample enquiries into Demand Groups without confusing potential vs confirmed",
    "growth_coach": "Answers artisan business questions strictly from their own permitted DB metrics",
}


class CentralOrchestrator:
    def _log_execution(self, db: Session, user: User, agent_name: str, action: str, meta: dict) -> None:
        db.add(
            AuditLog(
                actor_user_id=user.id,
                actor_role=user.role,
                action=f"agent:{agent_name}:{action}",
                entity_type="agent_orchestration",
                entity_id=agent_name,
                details=meta,
            )
        )
        db.flush()

    # 1 & 2. VOICE AGENT + PRODUCT AGENT: Voice-to-Business Listing
    def voice_to_product_draft(
        self,
        db: Session,
        user: User,
        *,
        transcript: str,
        language: str = "ta",
        material_cost: float = 0.0,
        labour_cost: float = 0.0,
        other_cost: float = 0.0,
        estimated_hours: float = 5.0,
        image_path: Optional[str] = None,
    ) -> dict:
        if user.role not in ("artisan", "cooperative", "admin"):
            raise PermissionError("Only artisans or cooperatives can generate product drafts.")

        system_prompt = (
            "You are the Voice & Product Agent for KALAI CONNECT AI. Convert the artisan's spoken "
            "product description into structured bilingual (English + Tamil) fields. NEVER invent "
            "certifications, dimensions, or materials not mentioned. Keep ai_observed separate from declared. "
            "Return JSON with keys: title_en, title_ta, description_en, description_ta, category, "
            "craft_technique, materials_declared (list), tags (list), keywords (list), "
            "specifications (dict of only explicitly supplied facts), ai_observed_notes (list of visual observations if image given)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=f"Language: {language}\nArtisan transcript: {transcript}",
            image_path=image_path,
        )

        # Deterministic extraction fallback if Gemini key is absent
        if not ai_json:
            text_l = transcript.lower()
            if any(k in text_l or k in transcript for k in ["bag", "ப்பை", "embroider", "தையல்"]):
                cat, tech = "Embroidered Bags", "Hand Embroidery & Cotton Loom"
                title_en = "Handcrafted Embroidered Cotton Bag"
                title_ta = "கைவினை பூத்தையல் பருத்திப் பை"
                mats = ["Handloom Cotton", "Embroidery Thread"]
            elif any(k in text_l or k in transcript for k in ["saree", "silk", "பட்டு", "சேலை", "loom", "தறி"]):
                cat, tech = "Handloom Sarees", "Traditional Pit-Loom Weaving"
                title_en = "Handwoven Heritage Cotton-Silk Saree"
                title_ta = "பாரம்பரிய கைத்தறி சேலை"
                mats = ["Handspun Yarn", "Natural Dye"]
            elif any(k in text_l or k in transcript for k in ["clay", "pot", "terracotta", "மண்", "பானை"]):
                cat, tech = "Terracotta Pottery", "Wheel-Thrown & Kiln Fired Clay"
                title_en = "Traditional Hand-Thrown Terracotta Vessel"
                title_ta = "பாரம்பரிய மண்பாண்டக் கலைப்பொருள்"
                mats = ["River Clay"]
            else:
                cat, tech = "Handcrafted Heritage", "Traditional Artisan Craft"
                title_en = "Handcrafted Artisan Creation"
                title_ta = "கைவினைப் பாரம்பரியப் பொருள்"
                mats = ["Locally Sourced Natural Material"]

            if "cotton" in text_l or "பருத்தி" in transcript:
                if "Cotton" not in " ".join(mats):
                    mats.insert(0, "Cotton")
            if "natural" in text_l or "இயற்கை" in transcript:
                mats.append("Natural Dyes")

            specs = {}
            hr_match = re.search(r"(\d+)\s*(hour|hours|hr|மணி)", text_l)
            if hr_match:
                specs["declared_crafting_hours"] = f"{hr_match.group(1)} hours"

            ai_json = {
                "title_en": title_en,
                "title_ta": title_ta,
                "description_en": f"Crafted directly by the artisan: {transcript.strip()}",
                "description_ta": f"கைவினைக் கலைஞரின் நேரடி தயாரிப்பு: {transcript.strip()}",
                "category": cat,
                "craft_technique": tech,
                "materials_declared": list(dict.fromkeys(mats)),
                "tags": [cat.lower().replace(" ", "-"), "handmade-india", "artisan-direct"],
                "keywords": [cat, tech, "Tamil Nadu Craft", "Kalai Connect"],
                "specifications": specs,
                "ai_observed_notes": (
                    ["Visible handmade textile texture and stitched motif pattern (visual observation only, unverified)."]
                    if image_path
                    else ["No photo uploaded yet for visual observation."]
                ),
            }

        # Deterministic Pricing Agent check
        profit = calculate_profit_guardian(
            material_cost=material_cost,
            labour_cost=labour_cost,
            other_cost=other_cost,
            estimated_hours=estimated_hours,
        )

        result = {
            "draft": ai_json,
            "pricing_suggestion": profit.to_dict(),
            "declared_vs_observed": {
                "declared_by_artisan": {
                    "transcript": transcript,
                    "materials": ai_json.get("materials_declared", []),
                    "specifications": ai_json.get("specifications", {}),
                },
                "ai_observed": {
                    "notes": ai_json.get("ai_observed_notes", []),
                    "verification_status": "AI_OBSERVED (Not verified certification)",
                },
            },
            "human_approval_required": True,
            "ai_telemetry": telemetry,
        }
        self._log_execution(db, user, "voice_product_agent", "voice_to_product_draft", {"provider": telemetry["provider"]})
        return result

    # 1b. VOICE AGENT: Voice Capacity Calendar Parsing
    def parse_voice_capacity_command(self, db: Session, user: User, utterance: str) -> dict:
        system_prompt = (
            "Extract capacity calendar action from artisan utterance. "
            "Return JSON: action ('block_dates' | 'set_capacity' | 'materials_status'), "
            "start_date (YYYY-MM-DD), end_date (YYYY-MM-DD), weekly_units (int or null), "
            "reason (string), readback_en (string), readback_ta (string)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=f"Today is {date.today().isoformat()}. Utterance: {utterance}",
        )
        if not ai_json:
            today = date.today()
            is_block = any(w in utterance.lower() or w in utterance for w in ["unavailable", "block", "festival", "leave", "இல்லை", "விடுமுறை"])
            num_match = re.search(r"(\d+)", utterance)
            if is_block:
                start_d = today + timedelta(days=5)
                end_d = start_d + timedelta(days=4)
                ai_json = {
                    "action": "block_dates",
                    "start_date": start_d.isoformat(),
                    "end_date": end_d.isoformat(),
                    "weekly_units": None,
                    "reason": utterance.strip()[:120],
                    "readback_en": f"Confirm blocking your calendar from {start_d.isoformat()} to {end_d.isoformat()} ({utterance.strip()})?",
                    "readback_ta": f"{start_d.isoformat()} முதல் {end_d.isoformat()} வரை உங்கள் கால அட்டவணையை தடுக்க உறுதிப்படுத்தலாமா?",
                }
            else:
                units = int(num_match.group(1)) if num_match else 60
                ai_json = {
                    "action": "set_capacity",
                    "start_date": today.isoformat(),
                    "end_date": (today + timedelta(days=7)).isoformat(),
                    "weekly_units": units,
                    "reason": "Voice capacity update",
                    "readback_en": f"Confirm setting your available weekly capacity to {units} units?",
                    "readback_ta": f"வாராந்திர உற்பத்தி திறனை {units} யூனிட்டுகளாக அமைக்க உறுதிப்படுத்தலாமா?",
                }
        self._log_execution(db, user, "voice_agent", "parse_capacity", {"provider": telemetry["provider"]})
        return {"parsed": ai_json, "human_approval_required": True, "ai_telemetry": telemetry}

    # 7. NEGOTIATION & TRANSLATION AGENT: Buyer Requirement Translator + Offer Counter-Draft
    def translate_buyer_requirement(self, db: Session, user: User, requirement_text: str) -> dict:
        system_prompt = (
            "You are the Buyer Requirement Translator for KALAI CONNECT AI. Extract structured order parameters "
            "from buyer text and translate into clear, simple Tamil bullet points for a rural artisan. "
            "Return JSON: title, craft_category, quantity (int), materials (list), color_or_style, "
            "deadline_days (int), tamil_summary (string), english_bullets (list)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=requirement_text,
        )
        if not ai_json:
            qty_m = re.search(r"(\d[\d,]*)", requirement_text)
            qty = int(qty_m.group(1).replace(",", "")) if qty_m else 200
            days_m = re.search(r"(\d+)\s*(day|days)", requirement_text.lower())
            days = int(days_m.group(1)) if days_m else 30
            cat = "Embroidered Bags" if "bag" in requirement_text.lower() else (
                "Handloom Sarees" if "saree" in requirement_text.lower() or "stole" in requirement_text.lower() else "Handcrafted Textiles"
            )
            mats = ["Cotton"] if "cotton" in requirement_text.lower() else ["Natural Fiber"]
            ai_json = {
                "title": requirement_text.strip()[:90],
                "craft_category": cat,
                "quantity": qty,
                "materials": mats,
                "color_or_style": "Natural / Custom as specified",
                "deadline_days": days,
                "tamil_summary": (
                    f"• தேவைப்படும் பொருள்: {cat}\n"
                    f"• எண்ணிக்கை: {qty} யூனிட்கள்\n"
                    f"• கால அவகாசம்: {days} நாட்களுக்குள்\n"
                    f"• மூலப்பொருள்: {', '.join(mats)}"
                ),
                "english_bullets": [
                    f"Product / Craft: {cat}",
                    f"Quantity Requested: {qty} units",
                    f"Delivery Window: Within {days} days",
                    f"Materials Noted: {', '.join(mats)}",
                ],
            }
        self._log_execution(db, user, "negotiation_agent", "translate_requirement", {"provider": telemetry["provider"]})
        return {"translation": ai_json, "ai_suggested_label": True, "ai_telemetry": telemetry}

    # 9. GROWTH COACH AGENT: Grounded strictly in artisan's real DB stats
    def growth_coach_reply(self, db: Session, user: User, artisan: ArtisanProfile, question: str) -> dict:
        products = db.query(Product).filter(Product.artisan_id == artisan.id).all()
        enquiries = db.query(BuyerEnquiry).filter(BuyerEnquiry.artisan_id == artisan.id).all()
        pending_enq = [e for e in enquiries if e.status == "pending"]
        published = [p for p in products if p.status == "published"]

        metrics_context = {
            "artisan_name": artisan.display_name,
            "primary_craft": artisan.primary_craft,
            "published_products": len(published),
            "total_products": len(products),
            "pending_enquiries": len(pending_enq),
            "weekly_capacity_units": artisan.weekly_capacity_units,
            "declared_min_hourly_wage": artisan.declared_min_hourly_wage,
            "verification_status": artisan.verification_status,
        }

        system_prompt = (
            "You are the Kalai Connect Growth Coach. Answer ONLY using the verified artisan metrics provided below. "
            "Never fabricate sales figures or market guarantees. Reply in concise English and Tamil."
            "Return JSON: answer_en, answer_ta, recommended_next_steps (list of strings)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=f"Metrics: {metrics_context}\nQuestion: {question}",
        )
        if not ai_json:
            tips = []
            if artisan.verification_status != "verified":
                tips.append("Submit workshop/loom photo in Verification to boost buyer trust.")
            if len(published) == 0:
                tips.append("Approve and publish your first product via Voice-to-Business.")
            if len(pending_enq) > 0:
                tips.append(f"Review {len(pending_enq)} pending buyer enquiry(s) using Profit Guardian before replying.")
            if not tips:
                tips.append("Keep your Capacity Calendar updated weekly to receive bulk collective allocations.")

            ai_json = {
                "answer_en": (
                    f"Based on your live studio data: you have {len(published)} published product(s), "
                    f"{len(pending_enq)} pending buyer enquiry(s), and {artisan.weekly_capacity_units} units/week capacity "
                    f"(Verification: {artisan.verification_status})."
                ),
                "answer_ta": (
                    f"உங்கள் ஸ்டுடியோ தரவுகளின்படி: {len(published)} வெளியிடப்பட்ட தயாரிப்புகள், "
                    f"{len(pending_enq)} நிலுவையில் உள்ள வாங்குபவர் விசாரணைகள், வாரத்திற்கு {artisan.weekly_capacity_units} யூனிட் திறன் உள்ளது."
                ),
                "recommended_next_steps": tips,
            }
        self._log_execution(db, user, "growth_coach", "answer_query", {"provider": telemetry["provider"]})
        return {"metrics_used": metrics_context, "coach_response": ai_json, "ai_telemetry": telemetry}

    # CRAFT BRIEF TRANSLATOR (Buyer Moodboard / Reference Image -> AI Draft Production Brief)
    def translate_design_moodboard(
        self,
        db: Session,
        user: User,
        *,
        mood_notes: str,
        image_path: Optional[str] = None,
    ) -> dict:
        system_prompt = (
            "You are the Craft Brief Translator. Convert a buyer's moodboard image and notes into a structured "
            "AI-SUGGESTED draft production brief for an Indian artisan. Never claim guaranteed manufacturing feasibility "
            "from an image alone; include clarification questions for the artisan. "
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
                    f"AI வரைவு சுருக்கம்: {mood_notes[:120]}. பரிந்துரைக்கப்பட்ட கலை: கைத்தறி பருத்தி + பூத்தையல். "
                    "கலைஞர் சரிபார்த்து உறுதிப்படுத்திய பிறகே உற்பத்தி சாத்தியம் உறுதி செய்யப்படும்."
                ),
            }
        self._log_execution(db, user, "product_agent", "craft_brief_translator", {"provider": telemetry["provider"]})
        return {
            "ai_draft_brief": ai_json,
            "disclaimer": "AI-generated draft only. Does not guarantee manufacturing feasibility until reviewed and approved by the artisan.",
            "human_approval_required": True,
            "ai_telemetry": telemetry,
        }


orchestrator = CentralOrchestrator()
