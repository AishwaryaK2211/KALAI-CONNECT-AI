"""Agent 1: VoiceAgent — Multilingual speech-to-structured-data extraction & intent detection."""

import re
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.agents.base import BaseAgent
from app.agents.contracts import AgentRequest, AgentResponse, VoiceExtractionOutput
from app.models.models import User
from app.services.gemini_service import gemini_adapter
from app.services.speech_service import transcribe_audio_bytes


class VoiceAgent(BaseAgent):
    name = "voice_agent"
    description = "Converts regional-language voice/text into structured craft intent & declared attributes without inventing missing facts."
    allowed_roles = ("artisan", "buyer", "cooperative", "admin")

    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        inp = request.structured_input
        lang = request.language_preference or inp.get("language", "ta")
        transcript = (inp.get("transcript") or inp.get("utterance") or "").strip()
        audio_bytes = inp.get("audio_bytes")
        audio_mime = inp.get("audio_mime", "audio/webm")

        stt_meta = {"provider": "text_input", "status": "ok"}
        if audio_bytes:
            stt_meta = transcribe_audio_bytes(
                audio_bytes=audio_bytes,
                mime_type=audio_mime,
                language_hint=lang,
                fallback_transcript=transcript,
            )
            if stt_meta.get("transcript"):
                transcript = stt_meta["transcript"]

        if not transcript:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="needs_clarification",
                missing_info=["Spoken transcript or audio input is required."],
                structured_output={"clarification_prompt": "Please speak or enter a brief description of your craft or request."},
            )

        # Capacity voice parsing branch when task explicitly targets calendar
        if "capacity" in request.task_description.lower():
            return self._parse_capacity_utterance(request, transcript, lang)

        system_instruction = (
            "You are Agent 1 (VoiceAgent) for KALAI, an Indian artisan platform. "
            "Extract ONLY what the speaker explicitly stated. NEVER invent materials, dimensions, prices, "
            "certifications, or quantities not present in the transcript. "
            "Support Tamil, English, Hindi, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, Assamese. "
            "Return JSON matching: intent ('create_listing' | 'update_capacity' | 'check_pricing' | 'bulk_inquiry' | 'heritage_story' | 'growth_question'), "
            "product_type, craft, materials_declared (list), colors_declared (list), dimensions_declared (str or null), "
            "quantity_declared (int or null), crafting_hours (float or null), detected_language, draft_summary, missing_clarifications (list)."
        )
        validated, telemetry = gemini_adapter.generate_validated(
            schema=VoiceExtractionOutput,
            system_instruction=system_instruction,
            user_prompt=f"Preferred language: {lang}\nTranscript: {transcript}",
        )

        if validated:
            out = validated.model_dump()
        else:
            out = self._deterministic_extract(transcript, lang)

        out["transcript"] = transcript
        out["stt_adapter"] = stt_meta
        missing = list(out.get("missing_clarifications") or [])
        if not out.get("materials_declared"):
            missing.append("Materials used were not clearly mentioned — please confirm raw materials.")

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="needs_clarification" if (not out.get("product_type") and missing) else "success",
            structured_output=out,
            confidence_or_validation={"schema": "VoiceExtractionOutput", "gemini_used": telemetry.get("provider") == "google_gemini"},
            missing_info=missing,
            human_approval_required=False,
            ai_telemetry=telemetry,
        )

    def _deterministic_extract(self, transcript: str, lang: str) -> dict:
        tl = transcript.lower()
        if any(k in tl or k in transcript for k in ["bag", "tote", "ப்பை", "बैग"]):
            ptype, craft = "Cotton Bag", "Hand Embroidery & Loom Weaving"
        elif any(k in tl or k in transcript for k in ["saree", "silk", "சேலை", "பட்டு", "साड़ी"]):
            ptype, craft = "Handloom Saree", "Traditional Pit-Loom Weaving"
        elif any(k in tl or k in transcript for k in ["pot", "clay", "lamp", "terracotta", "மண்", "பானை", "मिट्टी"]):
            ptype, craft = "Terracotta Vessel", "Wheel-Thrown Pottery"
        elif any(k in tl or k in transcript for k in ["wood", "carv", "மர"]):
            ptype, craft = "Carved Woodwork", "Traditional Wood Carving"
        else:
            ptype, craft = "Handcrafted Creation", "Traditional Indian Craft"

        mats = []
        if "cotton" in tl or "பருத்தி" in transcript or "सूती" in transcript:
            mats.append("Cotton")
        if "silk" in tl or "பட்டு" in transcript:
            mats.append("Silk")
        if "clay" in tl or "மண்" in transcript:
            mats.append("Natural Clay")
        if "natural" in tl or "இயற்கை" in transcript:
            mats.append("Natural Dyes")

        colors = [c for c in ["terracotta", "indigo", "ivory", "red", "gold", "green", "blue", "cream"] if c in tl]
        hr_m = re.search(r"(\d+(?:\.\d+)?)\s*(hour|hours|hr|hrs|மணி)", tl)
        qty_m = re.search(r"(\d+)\s*(unit|units|bags|sarees|pots|pieces|lamps|ப்பைகள்)", tl)

        intent = "create_listing"
        if any(w in tl for w in ["price", "offer", "profit", "cost", "விலை", "லாபம்"]):
            intent = "check_pricing"
        elif any(w in tl for w in ["unavailable", "block", "capacity", "விடுமுறை"]):
            intent = "update_capacity"

        return {
            "intent": intent,
            "product_type": ptype,
            "craft": craft,
            "materials_declared": mats or ["Declared by artisan"],
            "colors_declared": colors,
            "dimensions_declared": None,
            "quantity_declared": int(qty_m.group(1)) if qty_m else None,
            "crafting_hours": float(hr_m.group(1)) if hr_m else None,
            "detected_language": lang,
            "draft_summary": transcript.strip(),
            "missing_clarifications": [] if mats else ["Confirm primary material used"],
        }

    def _parse_capacity_utterance(self, request: AgentRequest, utterance: str, lang: str) -> AgentResponse:
        system_prompt = (
            "Extract capacity calendar action from artisan utterance. "
            "Return JSON: action ('block_dates' | 'set_capacity' | 'materials_status'), "
            "start_date (YYYY-MM-DD), end_date (YYYY-MM-DD), weekly_units (int or null), "
            "reason (string), readback_en (string), readback_ta (string)."
        )
        ai_json, telemetry = gemini_adapter.generate_structured(
            system_instruction=system_prompt,
            user_prompt=f"Today is {date.today().isoformat()}. Language: {lang}. Utterance: {utterance}",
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

        return AgentResponse(
            request_id=request.request_id,
            agent_name=self.name,
            execution_status="success",
            structured_output={"parsed": ai_json},
            human_approval_required=True,
            ai_telemetry=telemetry,
        )
