"""Standard communication contracts and typed schemas for KALAI's Central Orchestrator and 9 Specialised Agents."""

from typing import Any, Literal, Optional
import uuid
import re

from pydantic import BaseModel, Field, field_validator


AgentName = Literal[
    "voice_agent",
    "product_agent",
    "passport_agent",
    "pricing_agent",
    "matching_agent",
    "collaboration_agent",
    "negotiation_agent",
    "demand_agent",
    "growth_coach",
]

ExecutionStatus = Literal["success", "partial", "needs_clarification", "permission_denied", "failed"]


class AgentRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: f"req-{uuid.uuid4().hex[:12]}")
    user_id: int
    user_role: str
    agent_name: AgentName
    task_description: str
    structured_input: dict[str, Any] = Field(default_factory=dict)
    app_context: dict[str, Any] = Field(default_factory=dict)
    language_preference: str = "en"
    permission_context: dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    request_id: str
    agent_name: str
    execution_status: ExecutionStatus
    structured_output: dict[str, Any] = Field(default_factory=dict)
    confidence_or_validation: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)
    human_approval_required: bool = False
    ai_telemetry: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float = 0.0


class AgentExecutionStep(BaseModel):
    step_order: int
    agent_name: str
    task_description: str
    execution_status: ExecutionStatus
    human_approval_required: bool = False
    latency_ms: float = 0.0
    provider: str = "deterministic"


class OrchestratorRequest(BaseModel):
    request_id: str = Field(default_factory=lambda: f"orch-{uuid.uuid4().hex[:12]}")
    workflow: Optional[str] = None  # Auto-detected from intent if omitted
    intent_text: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    language_preference: str = "en"
    idempotency_key: Optional[str] = None


class OrchestratorResponse(BaseModel):
    request_id: str
    workflow: str
    execution_status: ExecutionStatus
    steps_executed: list[AgentExecutionStep] = Field(default_factory=list)
    agent_outputs: dict[str, Any] = Field(default_factory=dict)
    final_result: dict[str, Any] = Field(default_factory=dict)
    human_approval_required: bool = False
    missing_info: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


# --- Typed Schemas for Gemini Output Validation Across Agents ---

class VoiceExtractionOutput(BaseModel):
    intent: str = "create_listing"
    product_type: str = "Handcrafted Creation"
    craft: str = "Traditional Artisan Craft"
    materials_declared: list[str] = Field(default_factory=list)
    colors_declared: list[str] = Field(default_factory=list)
    dimensions_declared: Optional[str] = None
    quantity_declared: Optional[int] = None
    crafting_hours: Optional[float] = None
    detected_language: str = "en"
    draft_summary: str = ""
    missing_clarifications: list[str] = Field(default_factory=list)

    # Gemini sometimes returns "20 bags", "4 hours", a single string instead of a list, or null
    # for strings. Coerce those instead of discarding the whole (otherwise valid) extraction.
    @field_validator("quantity_declared", mode="before")
    @classmethod
    def _int_from_text(cls, v):
        if v is None or isinstance(v, int):
            return v
        m = re.search(r"\d+", str(v))
        return int(m.group()) if m else None

    @field_validator("crafting_hours", mode="before")
    @classmethod
    def _float_from_text(cls, v):
        if v is None or isinstance(v, (int, float)):
            return v
        m = re.search(r"\d+(?:\.\d+)?", str(v))
        return float(m.group()) if m else None

    @field_validator("materials_declared", "colors_declared", "missing_clarifications", mode="before")
    @classmethod
    def _list_from_text(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return [str(x) for x in v]

    @field_validator("intent", "product_type", "craft", "detected_language", "draft_summary", mode="before")
    @classmethod
    def _str_or_default(cls, v, info):
        defaults = {"intent": "create_listing", "product_type": "Handcrafted Creation", "craft": "Traditional Artisan Craft",
                    "detected_language": "en", "draft_summary": ""}
        return defaults[info.field_name] if v is None else str(v)

    @field_validator("dimensions_declared", mode="before")
    @classmethod
    def _dims_str(cls, v):
        return None if v is None else str(v)


class ProductListingOutput(BaseModel):
    title_en: str
    title_ta: str
    title_localized: Optional[str] = None
    description_en: str
    description_ta: str
    description_localized: Optional[str] = None
    category: str
    craft_technique: str
    materials_declared: list[str] = Field(default_factory=list)
    specifications: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    ai_observed_notes: list[str] = Field(default_factory=list)


class PricingExplanationOutput(BaseModel):
    explanation_en: str
    explanation_localized: str
    actionable_guidance: list[str] = Field(default_factory=list)


class NegotiationAssistantOutput(BaseModel):
    offer_assessment: str
    recommended_counter_message_en: str
    recommended_counter_message_localized: str
    negotiation_summary: str


class GrowthCoachOutput(BaseModel):
    answer_en: str
    answer_ta: str
    answer_localized: Optional[str] = None
    recommended_next_steps: list[str] = Field(default_factory=list)
