"""Agentic AI Router — Central Orchestrator, 9 Specialised Agents, Audio Transcription & Execution Logs."""

from typing import Any, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.contracts import OrchestratorRequest
from app.agents.orchestrator import orchestrator
from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import AgentExecutionLog, User

router = APIRouter(prefix="/api/agents", tags=["Agentic AI Orchestrator"])
settings = get_settings()


class SingleAgentRunRequest(BaseModel):
    task_description: str = "Execute specialised agent task"
    structured_input: dict[str, Any] = Field(default_factory=dict)
    language_preference: str = "en"
    workflow_name: str = "direct_agent"


@router.get("/registry")
def get_agent_registry(current_user: User = Depends(get_current_user)):
    """Return all 9 registered specialised agents, capabilities, and allowed roles."""
    return {
        "orchestrator": "CentralOrchestrator",
        "max_steps": settings.AGENT_MAX_STEPS,
        "workflow_timeout_seconds": settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
        "gemini_model": settings.GEMINI_MODEL,
        "gemini_configured": bool(settings.GOOGLE_GEMINI_API_KEY.strip()),
        "agents": orchestrator.list_registry(),
    }


@router.post("/orchestrate")
def run_orchestrated_workflow(
    req: OrchestratorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute an end-to-end or intent-routed multi-agent workflow under CentralOrchestrator guardrails."""
    res = orchestrator.orchestrate(db, current_user, req)
    if res.execution_status == "permission_denied":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=res.errors[0] if res.errors else "Permission denied for requested workflow.",
        )
    return res.model_dump()


@router.post("/{agent_name}/run")
def run_single_agent(
    agent_name: str,
    req: SingleAgentRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute one specialised agent by name with RBAC & execution logging."""
    if agent_name not in orchestrator.registry:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found.")

    res = orchestrator.run_agent(
        db,
        current_user,
        agent_name,
        req.structured_input,
        task_description=req.task_description,
        language_preference=req.language_preference,
        workflow_name=req.workflow_name,
    )
    if res.execution_status == "permission_denied":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=res.errors[0] if res.errors else f"Role '{current_user.role}' cannot invoke '{agent_name}'.",
        )
    return res.model_dump()


@router.post("/voice/transcribe")
async def voice_agent_audio_upload(
    language: str = Form("ta"),
    transcript: str = Form(""),
    task_description: str = Form("Extract structured craft listing from spoken audio"),
    audio: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Accept uploaded audio bytes + optional transcript and route through VoiceAgent."""
    audio_bytes = None
    audio_mime = "audio/webm"
    if audio is not None:
        audio_bytes = await audio.read()
        if len(audio_bytes) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Audio file exceeds upload size limit.")
        audio_mime = audio.content_type or "audio/webm"

    res = orchestrator.run_agent(
        db,
        current_user,
        "voice_agent",
        {
            "transcript": transcript,
            "language": language,
            "audio_bytes": audio_bytes,
            "audio_mime": audio_mime,
        },
        task_description=task_description,
        language_preference=language,
        workflow_name="VOICE_TRANSCRIPTION",
    )
    return res.model_dump()


@router.get("/logs")
def list_agent_execution_logs(
    agent_name: Optional[str] = None,
    workflow_name: Optional[str] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return agent execution audit logs scoped strictly to user permissions."""
    q = db.query(AgentExecutionLog)
    if current_user.role not in ("admin", "cooperative"):
        q = q.filter(AgentExecutionLog.user_id == current_user.id)
    if agent_name:
        q = q.filter(AgentExecutionLog.agent_name == agent_name)
    if workflow_name:
        q = q.filter(AgentExecutionLog.workflow_name == workflow_name)

    rows = q.order_by(AgentExecutionLog.created_at.desc()).limit(max(1, min(limit, 200))).all()
    return [
        {
            "id": r.id,
            "request_id": r.request_id,
            "user_id": r.user_id,
            "user_role": r.user_role,
            "workflow_name": r.workflow_name,
            "agent_name": r.agent_name,
            "step_order": r.step_order,
            "execution_status": r.execution_status,
            "ai_provider": r.ai_provider,
            "latency_ms": r.latency_ms,
            "human_approval_required": r.human_approval_required,
            "error_message": r.error_message,
            "output_summary": r.output_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
