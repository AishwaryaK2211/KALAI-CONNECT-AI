"""Base Agent abstract class enforcing role permissions, contract validation, and timing."""

from abc import ABC, abstractmethod
import time
from sqlalchemy.orm import Session

from app.agents.contracts import AgentName, AgentRequest, AgentResponse
from app.models.models import User


class BaseAgent(ABC):
    name: AgentName
    description: str
    allowed_roles: tuple[str, ...] = ("artisan", "buyer", "cooperative", "admin")

    def execute(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        t0 = time.perf_counter()
        if user.role not in self.allowed_roles:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="permission_denied",
                errors=[f"Role '{user.role}' is not permitted to invoke {self.name}."],
                latency_ms=round((time.perf_counter() - t0) * 1000, 1),
            )
        try:
            resp = self._run(db, user, request)
            resp.latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            return resp
        except Exception as exc:
            return AgentResponse(
                request_id=request.request_id,
                agent_name=self.name,
                execution_status="failed",
                errors=[f"{type(exc).__name__}: {str(exc)[:220]}"],
                latency_ms=round((time.perf_counter() - t0) * 1000, 1),
            )

    @abstractmethod
    def _run(self, db: Session, user: User, request: AgentRequest) -> AgentResponse:
        raise NotImplementedError
