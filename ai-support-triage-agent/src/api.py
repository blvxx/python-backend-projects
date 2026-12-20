"""Minimal HTTP adapter for the human-reviewed support triage workflow."""

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.agent import CaseTriageAgent, InvalidIncidentReport
from src.knowledge import KnowledgeBase
from src.provider import AgentProviderError, OpenAITriageProvider
from src.schemas import SupportTriageResult

logger = logging.getLogger(__name__)


class TriageRequest(BaseModel):
    """Bounded HTTP input; incident text is never logged by this adapter."""

    model_config = ConfigDict(extra="forbid")

    incident_report: str = Field(min_length=20, max_length=8000)

    @field_validator("incident_report", mode="before")
    @classmethod
    def strip_incident_report(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


def _build_default_agent() -> CaseTriageAgent:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    model = os.getenv("OPENAI_MODEL", "gpt-6.2-astra").strip()
    root = Path(__file__).resolve().parents[1]
    knowledge = KnowledgeBase.from_json(root / "knowledge_base" / "runbooks.json")
    provider = OpenAITriageProvider(api_key=api_key, model=model)
    return CaseTriageAgent(knowledge, provider)


def create_app(agent: CaseTriageAgent | None = None) -> FastAPI:
    """Create an API instance; tests can inject a fake-provider agent."""

    service = FastAPI(
        title="AI Support Triage Agent",
        version="1.0.0",
        description=(
            "Evidence-grounded first-pass incident triage. Results are proposals "
            "for human review; this service does not execute operational actions."
        ),
    )
    service.state.agent = agent

    def get_agent() -> CaseTriageAgent:
        current = service.state.agent
        if current is not None:
            return current
        try:
            current = _build_default_agent()
        except (RuntimeError, ValueError):
            logger.warning("Support triage API is not configured")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Triage provider is not configured",
            ) from None
        service.state.agent = current
        return current

    @service.get("/health/live", tags=["health"])
    async def liveness() -> dict[str, str]:
        """Report that the HTTP process is running; no provider call is made."""

        return {"status": "ok"}

    @service.get(
        "/health/ready",
        tags=["health"],
        responses={503: {"description": "Triage provider is not configured"}},
    )
    async def readiness() -> dict[str, str]:
        """Check local provider configuration, not remote model availability."""

        configured = service.state.agent is not None or bool(
            os.getenv("OPENAI_API_KEY", "").strip()
        )
        if not configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Triage provider is not configured",
            )
        return {"status": "ready", "provider": "configured"}

    @service.post(
        "/v1/triage",
        response_model=SupportTriageResult,
        tags=["triage"],
        summary="Analyse an incident using current runbook evidence",
        responses={
            503: {
                "description": (
                    "Provider is not configured or automated triage is temporarily unavailable"
                )
            }
        },
    )
    async def triage(request: TriageRequest) -> SupportTriageResult:
        """Return a structured proposal; never execute the suggested checks."""

        current = get_agent()
        try:
            return await current.triage(request.incident_report)
        except InvalidIncidentReport as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        except AgentProviderError as exc:
            logger.warning(
                "Support triage provider failed",
                extra={"failure_type": type(exc).__name__},
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Automated triage is temporarily unavailable; no diagnosis was produced",
            ) from None

    return service


app = create_app()
