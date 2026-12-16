"""Central Agentic AI Orchestrator for KALAI.

Routes user requests and multi-agent workflows across the 9 Specialised Agents,
enforces role-based permissions, loop/step/timeout guardrails, idempotency,
and logs every step into AgentExecutionLog + AuditLog without ever bypassing
deterministic business engines or the Human Approval Gate.
"""

import time
import uuid
from typing import Any, Optional
from sqlalchemy.orm import Session

from app.agents.contracts import (
    AgentExecutionStep,
    AgentRequest,
    AgentResponse,
    OrchestratorRequest,
    OrchestratorResponse,
)
from app.agents.specialised import (
    CollaborationAgent,
    DemandAgent,
    GrowthCoachAgent,
    MatchingAgent,
    NegotiationAgent,
    PassportAgent,
    PricingAgent,
    ProductAgent,
    VoiceAgent,
)
from app.core.config import get_settings
from app.models.models import AgentExecutionLog, ArtisanProfile, AuditLog, User


def _sanitize_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Strip raw binary blobs and truncate long strings before persisting logs."""
    cleaned: dict[str, Any] = {}
    for k, v in (data or {}).items():
        if k in ("audio_bytes", "password", "token", "GOOGLE_GEMINI_API_KEY"):
            cleaned[k] = "<redacted>" if k != "audio_bytes" else f"<{len(v) if isinstance(v, (bytes, bytearray)) else 0} bytes>"
        elif isinstance(v, str) and len(v) > 300:
            cleaned[k] = v[:300] + "..."
        elif isinstance(v, dict):
            cleaned[k] = {sk: (str(sv)[:120] if isinstance(sv, str) and len(sv) > 120 else sv) for sk, sv in list(v.items())[:10]}
        elif isinstance(v, list):
            cleaned[k] = v[:10]
        else:
            cleaned[k] = v
    return cleaned


class CentralOrchestrator:
    """Coordinates specialised agents cleanly while keeping artisans and admins in control."""

    def __init__(self) -> None:
        self.registry = {
            "voice_agent": VoiceAgent(),
            "product_agent": ProductAgent(),
            "passport_agent": PassportAgent(),
            "pricing_agent": PricingAgent(),
            "matching_agent": MatchingAgent(),
            "collaboration_agent": CollaborationAgent(),
            "negotiation_agent": NegotiationAgent(),
            "demand_agent": DemandAgent(),
            "growth_coach": GrowthCoachAgent(),
        }
        # In-process idempotency cache keyed by (user_id, idempotency_key)
        self._idempotency_cache: dict[tuple[int, str], OrchestratorResponse] = {}

    def list_registry(self) -> list[dict[str, Any]]:
        return [
            {
                "agent_name": agent.name,
                "description": agent.description,
                "allowed_roles": list(agent.allowed_roles),
            }
            for agent in self.registry.values()
        ]

    def _log_step(
        self,
        db: Session,
        *,
        request_id: str,
        user: User,
        workflow_name: str,
        step_order: int,
        inp: dict[str, Any],
        resp: AgentResponse,
    ) -> None:
        try:
            row = AgentExecutionLog(
                request_id=request_id,
                user_id=user.id,
                user_role=user.role,
                workflow_name=workflow_name,
                agent_name=resp.agent_name,
                step_order=step_order,
                execution_status=resp.execution_status,
                input_summary=_sanitize_summary(inp),
                output_summary=_sanitize_summary(resp.structured_output),
                ai_provider=str((resp.ai_telemetry or {}).get("provider", "deterministic")),
                latency_ms=float(resp.latency_ms or 0.0),
                human_approval_required=bool(resp.human_approval_required),
                error_message="; ".join(resp.errors) if resp.errors else None,
            )
            db.add(row)
            db.commit()
        except Exception:
            db.rollback()

    def _audit_workflow(
        self,
        db: Session,
        *,
        user: User,
        workflow_name: str,
        request_id: str,
        steps: list[AgentExecutionStep],
        status: str,
    ) -> None:
        try:
            db.add(
                AuditLog(
                    actor_user_id=user.id,
                    actor_role=user.role,
                    action=f"orchestrator_{workflow_name.lower()}",
                    entity_type="agent_workflow",
                    entity_id=request_id,
                    details={
                        "status": status,
                        "agents": [s.agent_name for s in steps],
                        "step_count": len(steps),
                    },
                )
            )
            db.commit()
        except Exception:
            db.rollback()

    def run_agent(
        self,
        db: Session,
        user: User,
        agent_name: str,
        structured_input: dict[str, Any],
        *,
        task_description: str = "Direct agent invocation",
        language_preference: str = "en",
        workflow_name: str = "direct_agent",
        step_order: int = 1,
        request_id: Optional[str] = None,
        app_context: Optional[dict[str, Any]] = None,
    ) -> AgentResponse:
        req_id = request_id or f"req-{uuid.uuid4().hex[:12]}"
        agent = self.registry.get(agent_name)
        if not agent:
            return AgentResponse(
                request_id=req_id,
                agent_name=agent_name,
                execution_status="failed",
                errors=[f"Unknown agent '{agent_name}'."],
            )

        req = AgentRequest(
            request_id=req_id,
            user_id=user.id,
            user_role=user.role,
            agent_name=agent.name,  # type: ignore[arg-type]
            task_description=task_description,
            structured_input=structured_input,
            app_context=app_context or {},
            language_preference=language_preference,
            permission_context={"role": user.role, "user_id": user.id},
        )
        resp = agent.execute(db, user, req)
        self._log_step(
            db,
            request_id=req_id,
            user=user,
            workflow_name=workflow_name,
            step_order=step_order,
            inp=structured_input,
            resp=resp,
        )
        return resp

    def _detect_workflow(self, intent_text: str, payload: dict[str, Any]) -> str:
        t = (intent_text or "").lower()
        if "capacity" in t or "block" in t or "unavailable" in t or "utterance" in payload:
            return "VOICE_CAPACITY"
        if "mood_notes" in payload or "moodboard" in t or "design brief" in t:
            return "DESIGN_BRIEF"
        if "bulk_requirement_id" in payload or "collaborat" in t or "allocate" in t:
            return "BULK_COLLABORATION"
        if "enquiry_id" in payload or "negotiate" in t or "counter" in t:
            return "NEGOTIATION_ASSIST"
        if "demand" in t or "pool" in t:
            return "DEMAND_AGGREGATION"
        if "match" in t or "discover" in t or "find artisan" in t:
            return "BUYER_DISCOVERY"
        if "passport" in t or "qr" in t:
            return "PASSPORT_GENERATION"
        if "growth" in t or "coach" in t or "advice" in t or "earn" in t or "question" in payload:
            return "GROWTH_COACHING"
        if "profit" in t or "pricing" in t or "break-even" in t:
            return "PRICING_ANALYSIS"
        return "PRODUCT_CREATION"

    def orchestrate(self, db: Session, user: User, req: OrchestratorRequest) -> OrchestratorResponse:
        settings = get_settings()

        # Idempotency guard against duplicate trigger retries
        if req.idempotency_key:
            cache_key = (user.id, req.idempotency_key)
            if cache_key in self._idempotency_cache:
                return self._idempotency_cache[cache_key]

        workflow = (req.workflow or "").upper().strip() or self._detect_workflow(req.intent_text or "", req.payload)
        lang = req.language_preference or req.payload.get("language", "en")
        max_steps = max(1, int(settings.AGENT_MAX_STEPS))
        timeout_sec = max(5, int(settings.AGENT_WORKFLOW_TIMEOUT_SECONDS))
        started = time.perf_counter()

        visited: set[str] = set()
        steps_executed: list[AgentExecutionStep] = []
        agent_outputs: dict[str, Any] = {}
        missing_info: list[str] = []
        errors: list[str] = []
        human_approval_required = False

        def invoke_step(agent_name: str, task_desc: str, step_input: dict[str, Any]) -> Optional[AgentResponse]:
            nonlocal human_approval_required
            if len(steps_executed) >= max_steps:
                errors.append(f"Orchestrator step limit ({max_steps}) reached; execution halted safely.")
                return None
            if (time.perf_counter() - started) > timeout_sec:
                errors.append(f"Workflow timeout ({timeout_sec}s) exceeded; execution halted safely.")
                return None
            if agent_name in visited:
                errors.append(f"Loop prevention guard blocked repeat call to '{agent_name}'.")
                return None

            visited.add(agent_name)
            resp = self.run_agent(
                db,
                user,
                agent_name,
                step_input,
                task_description=task_desc,
                language_preference=lang,
                workflow_name=workflow,
                step_order=len(steps_executed) + 1,
                request_id=req.request_id,
            )
            steps_executed.append(
                AgentExecutionStep(
                    step_order=len(steps_executed) + 1,
                    agent_name=agent_name,
                    task_description=task_desc,
                    execution_status=resp.execution_status,
                    human_approval_required=resp.human_approval_required,
                    latency_ms=resp.latency_ms,
                    provider=str((resp.ai_telemetry or {}).get("provider", "deterministic")),
                )
            )
            agent_outputs[agent_name] = resp.model_dump()
            if resp.human_approval_required:
                human_approval_required = True
            missing_info.extend(resp.missing_info)
            errors.extend(resp.errors)
            return resp

        p = dict(req.payload)
        final_result: dict[str, Any] = {}

        if workflow == "PRODUCT_CREATION":
            v_resp = invoke_step(
                "voice_agent",
                "Extract craft details and materials from artisan transcript",
                {"transcript": p.get("transcript", ""), "language": lang, "audio_bytes": p.get("audio_bytes"), "audio_mime": p.get("audio_mime", "audio/webm")},
            )
            voice_out = v_resp.structured_output if v_resp else {}
            if v_resp and v_resp.execution_status != "permission_denied" and voice_out.get("transcript"):
                p_resp = invoke_step(
                    "product_agent",
                    "Generate bilingual listing draft and Declared vs AI Observed separation",
                    {
                        "transcript": voice_out.get("transcript", ""),
                        "voice_extraction": voice_out,
                        "image_path": p.get("image_path"),
                    },
                )
                listing_out = (p_resp.structured_output.get("listing") if p_resp else {}) or {}

                pr_resp = invoke_step(
                    "pricing_agent",
                    "Compute deterministic Profit Guardian breakdown and suggested price band",
                    {
                        "material_cost": p.get("material_cost", 0.0),
                        "labour_cost": p.get("labour_cost", 0.0),
                        "other_cost": p.get("other_cost", 0.0),
                        "packaging_cost": p.get("packaging_cost", 0.0),
                        "shipping_cost": p.get("shipping_cost", 0.0),
                        "offered_price": p.get("offered_price"),
                        "quantity": p.get("quantity", 1),
                        "estimated_hours": p.get("estimated_hours") or voice_out.get("crafting_hours") or 5.0,
                    },
                )
                pp_resp = invoke_step(
                    "passport_agent",
                    "Prepare Craft Passport provenance claim preview or QR",
                    {
                        "product_id": p.get("product_id"),
                        "craft_technique": listing_out.get("craft_technique", voice_out.get("craft", "Handcrafted Heritage")),
                        "materials_declared": listing_out.get("materials_declared", voice_out.get("materials_declared", [])),
                    },
                )
                final_result = {
                    "voice_extraction": voice_out,
                    "listing": listing_out,
                    "declared_vs_observed": p_resp.structured_output.get("declared_vs_observed", {}) if p_resp else {},
                    "profit_guardian": pr_resp.structured_output if pr_resp else {},
                    "passport_preview": pp_resp.structured_output if pp_resp else {},
                }

        elif workflow == "BULK_COLLABORATION":
            n_resp = None
            if p.get("requirement_text") or p.get("raw_prompt"):
                n_resp = invoke_step(
                    "negotiation_agent",
                    "Translate bulk buyer requirement into structured craft spec & Tamil summary",
                    {"requirement_text": p.get("requirement_text") or p.get("raw_prompt")},
                )
            trans_spec = n_resp.structured_output if n_resp else {}
            craft_cat = p.get("craft_category") or trans_spec.get("craft_category", "Handloom")
            qty = int(p.get("quantity") or trans_spec.get("quantity") or 50)
            budget = float(p.get("budget_per_unit") or trans_spec.get("budget_per_unit") or 900.0)

            d_resp = invoke_step(
                "demand_agent",
                "Inspect compatible buyer demand pools separately from confirmed orders",
                {"craft_category": craft_cat, "product_id": p.get("product_id"), "artisan_id": p.get("artisan_id")},
            )
            m_resp = invoke_step(
                "matching_agent",
                "Match eligible artisans by craft, capacity, and deadline",
                {"craft_category": craft_cat, "quantity": qty, "budget_per_unit": budget, "target_deadline": p.get("target_deadline")},
            )
            c_resp = invoke_step(
                "collaboration_agent",
                "Plan multi-artisan capacity split & deadline feasibility check",
                {
                    "bulk_requirement_id": p.get("bulk_requirement_id"),
                    "craft_category": craft_cat,
                    "quantity": qty,
                    "budget_per_unit": budget,
                    "target_deadline": p.get("target_deadline"),
                    "persist": bool(p.get("persist", False)),
                },
            )
            # Never fabricate artisan costs from the buyer budget: price only with real cost inputs.
            pr_resp = None
            if p.get("material_cost") is not None and p.get("labour_cost") is not None:
                pr_resp = invoke_step(
                    "pricing_agent",
                    "Evaluate per-unit artisan payout vs production costs",
                    {
                        "material_cost": p.get("material_cost"),
                        "labour_cost": p.get("labour_cost"),
                        "other_cost": p.get("other_cost", 0.0),
                        "offered_price": budget,
                        "quantity": qty,
                    },
                )
            else:
                missing_info.append("material_cost and labour_cost (artisan-provided) are needed for a payout viability check")
            final_result = {
                "translated_requirement": trans_spec,
                "demand_summary": d_resp.structured_output if d_resp else {},
                "matching": m_resp.structured_output if m_resp else {},
                "collaboration_plan": c_resp.structured_output if c_resp else {},
                "pricing_assessment": pr_resp.structured_output if pr_resp else {},
            }

        elif workflow == "BUYER_DISCOVERY":
            m_resp = invoke_step("matching_agent", "Rank eligible real artisans and published products", p)
            d_resp = invoke_step("demand_agent", "Check existing compatible demand pools", p)
            final_result = {
                "matching": m_resp.structured_output if m_resp else {},
                "demand_summary": d_resp.structured_output if d_resp else {},
            }

        elif workflow == "NEGOTIATION_ASSIST":
            if p.get("offered_price") is not None and p.get("material_cost") is not None:
                pr_resp = invoke_step("pricing_agent", "Compute deterministic offer viability", p)
                final_result["pricing_assessment"] = pr_resp.structured_output if pr_resp else {}
            n_resp = invoke_step("negotiation_agent", "Prepare fair bilingual negotiation guidance & counter-message", p)
            final_result["negotiation"] = n_resp.structured_output if n_resp else {}

        elif workflow == "DEMAND_AGGREGATION":
            d_resp = invoke_step("demand_agent", "Aggregate potential buyer demand without conflating confirmed orders", p)
            final_result = d_resp.structured_output if d_resp else {}

        elif workflow == "PRICING_ANALYSIS":
            pr_resp = invoke_step("pricing_agent", "Calculate deterministic Profit Guardian metrics", p)
            final_result = pr_resp.structured_output if pr_resp else {}

        elif workflow == "PASSPORT_GENERATION":
            pp_resp = invoke_step("passport_agent", "Generate or retrieve verified Craft Passport QR", p)
            final_result = pp_resp.structured_output if pp_resp else {}

        elif workflow == "GROWTH_COACHING":
            g_resp = invoke_step("growth_coach", "Generate DB-grounded artisan growth coaching guidance", p)
            final_result = g_resp.structured_output if g_resp else {}

        elif workflow == "VOICE_CAPACITY":
            v_resp = invoke_step("voice_agent", "Parse voice capacity calendar command", p)
            final_result = v_resp.structured_output if v_resp else {}

        elif workflow == "DESIGN_BRIEF":
            p_resp = invoke_step("product_agent", "Translate buyer moodboard notes & photo into AI craft brief", p)
            final_result = p_resp.structured_output if p_resp else {}

        else:
            errors.append(f"Unsupported workflow '{workflow}'.")

        # Overall status aggregation
        statuses = [s.execution_status for s in steps_executed]
        if any(st == "permission_denied" for st in statuses) and all(st in ("permission_denied", "failed") for st in statuses):
            overall_status = "permission_denied"
        elif any(st == "failed" for st in statuses) and not any(st in ("success", "partial") for st in statuses):
            overall_status = "failed"
        elif any(st == "needs_clarification" for st in statuses) and not any(st == "success" for st in statuses):
            overall_status = "needs_clarification"
        elif any(st in ("partial", "failed", "permission_denied") for st in statuses):
            overall_status = "partial"
        else:
            overall_status = "success"

        self._audit_workflow(
            db,
            user=user,
            workflow_name=workflow,
            request_id=req.request_id,
            steps=steps_executed,
            status=overall_status,
        )

        response = OrchestratorResponse(
            request_id=req.request_id,
            workflow=workflow,
            execution_status=overall_status,  # type: ignore[arg-type]
            steps_executed=steps_executed,
            agent_outputs=agent_outputs,
            final_result=final_result,
            human_approval_required=human_approval_required,
            missing_info=missing_info,
            errors=errors,
        )
        if req.idempotency_key:
            self._idempotency_cache[(user.id, req.idempotency_key)] = response
        return response

    # =========================================================================
    # Backwards-Compatible Methods Preserved for Existing KALAI API Routers
    # =========================================================================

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
        orch_res = self.orchestrate(
            db,
            user,
            OrchestratorRequest(
                workflow="PRODUCT_CREATION",
                intent_text="Create product listing draft from voice",
                language_preference=language,
                payload={
                    "transcript": transcript,
                    "language": language,
                    "material_cost": material_cost,
                    "labour_cost": labour_cost,
                    "other_cost": other_cost,
                    "estimated_hours": estimated_hours,
                    "image_path": image_path,
                },
            ),
        )
        fr = orch_res.final_result
        prod_telem = (orch_res.agent_outputs.get("product_agent") or {}).get("ai_telemetry", {})
        return {
            "voice_extraction": fr.get("voice_extraction", {}),
            "draft": fr.get("listing", {}),
            "profit_guardian": fr.get("profit_guardian", {}),
            "declared_vs_observed": fr.get("declared_vs_observed", {}),
            "passport_preview": fr.get("passport_preview", {}),
            "human_approval_required": True,
            "ai_telemetry": prod_telem,
            "orchestrator": {
                "request_id": orch_res.request_id,
                "workflow": orch_res.workflow,
                "human_approval_required": True,
                "agents_executed": [s.agent_name for s in orch_res.steps_executed],
            },
        }

    def parse_voice_capacity_command(self, db: Session, user: User, utterance: str) -> dict:
        resp = self.run_agent(
            db,
            user,
            "voice_agent",
            {"utterance": utterance},
            task_description="Parse artisan capacity calendar voice command",
            workflow_name="VOICE_CAPACITY",
        )
        return resp.structured_output

    def translate_buyer_requirement(self, db: Session, user: User, requirement_text: str) -> dict:
        resp = self.run_agent(
            db,
            user,
            "negotiation_agent",
            {"requirement_text": requirement_text},
            task_description="Translate buyer bulk requirement for artisans",
            language_preference="ta",
            workflow_name="BULK_REQUIREMENT_TRANSLATION",
        )
        return {
            "translation": resp.structured_output,
            "human_approval_required": True,
            "ai_telemetry": resp.ai_telemetry,
            "orchestrator": {
                "request_id": resp.request_id,
                "agent": "negotiation_agent",
                "human_approval_required": True,
            },
        }

    def growth_coach_reply(self, db: Session, user: User, artisan: ArtisanProfile, question: str) -> dict:
        resp = self.run_agent(
            db,
            user,
            "growth_coach",
            {"artisan_id": artisan.id, "question": question},
            task_description=question,
            language_preference=user.preferred_language or "ta",
            workflow_name="GROWTH_COACHING",
        )
        out = resp.structured_output
        return {
            "answer_en": out.get("answer_en", ""),
            "answer_ta": out.get("answer_ta", ""),
            "recommended_next_steps": out.get("recommended_next_steps", []),
            "context_snapshot": out.get("context_snapshot", {}),
            "ai_telemetry": resp.ai_telemetry,
            "orchestrator": {
                "request_id": resp.request_id,
                "agent": "growth_coach",
                "grounded_in_db": True,
            },
        }

    def translate_design_moodboard(
        self,
        db: Session,
        user: User,
        *,
        mood_notes: str,
        image_path: Optional[str] = None,
    ) -> dict:
        resp = self.run_agent(
            db,
            user,
            "product_agent",
            {"mood_notes": mood_notes, "image_path": image_path},
            task_description="Translate buyer moodboard brief into craft draft",
            language_preference=user.preferred_language or "ta",
            workflow_name="DESIGN_BRIEF",
        )
        return {
            "ai_draft_brief": resp.structured_output.get("ai_draft_brief", {}),
            "disclaimer": resp.structured_output.get("disclaimer", ""),
            "human_approval_required": True,
            "ai_telemetry": resp.ai_telemetry,
            "orchestrator": {
                "request_id": resp.request_id,
                "agent": "product_agent",
                "human_approval_required": True,
            },
        }


orchestrator = CentralOrchestrator()
