"""Record AI-assisted feature runs in agent_execution_logs (the same audit trail the orchestrator uses)."""

import uuid

from sqlalchemy.orm import Session

from app.models.models import AgentExecutionLog, User


def log_ai_run(db: Session, user: User, agent_name: str, telemetry: dict, *, input_summary: dict | None = None,
               output_summary: dict | None = None, approval_required: bool = False) -> None:
    ok = telemetry.get("provider") == "google_gemini"
    db.add(AgentExecutionLog(
        request_id=f"feat-{uuid.uuid4().hex[:12]}", user_id=user.id, user_role=user.role, workflow_name="feature_endpoint",
        agent_name=agent_name, step_order=1, execution_status="success" if ok else "partial",
        input_summary=input_summary or {}, output_summary=output_summary or {}, ai_provider=telemetry.get("provider", "deterministic"),
        latency_ms=float(telemetry.get("latency_ms") or 0.0), human_approval_required=approval_required,
        error_message=None if ok else (telemetry.get("failure_reason") or telemetry.get("reason") or telemetry.get("error")),
    ))
