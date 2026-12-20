from fastapi.testclient import TestClient

from src.agent import CaseTriageAgent
from src.api import create_app
from src.knowledge import KnowledgeBase
from src.provider import AgentProviderError
from src.schemas import Category, Severity, SupportTriageResult


class FakeProvider:
    async def analyze(self, *, incident_report: str, retrieved_context: str):
        assert "KB-NGINX-502" in retrieved_context
        return SupportTriageResult(
            severity=Severity.HIGH,
            category=Category.AVAILABILITY,
            summary="The upstream service may not be accepting connections.",
            root_cause_hypotheses=["The upstream listener may be unavailable."],
            read_only_checks=[
                "Inspect recent Nginx error-log entries for the failing upstream address and port."
            ],
            customer_reply_draft="We are investigating the upstream connectivity issue.",
            escalation_required=False,
            confidence=0.9,
            evidence_ids=["KB-NGINX-502"],
        )


class FailingProvider:
    async def analyze(self, *, incident_report: str, retrieved_context: str):
        raise AgentProviderError("sensitive provider diagnostic detail")


def make_agent(provider=None) -> CaseTriageAgent:
    from pathlib import Path

    knowledge = KnowledgeBase.from_json(
        Path(__file__).resolve().parents[1] / "knowledge_base" / "runbooks.json"
    )
    return CaseTriageAgent(knowledge, provider or FakeProvider())


def test_liveness_is_independent_of_provider_configuration() -> None:
    client = TestClient(create_app())

    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_requires_a_configured_provider(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = TestClient(create_app())

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Triage provider is not configured"


def test_readiness_accepts_an_injected_agent() -> None:
    client = TestClient(create_app(make_agent()))

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "provider": "configured"}


def test_triage_endpoint_returns_grounded_structured_result() -> None:
    client = TestClient(create_app(make_agent()))

    response = client.post(
        "/v1/triage",
        json={
            "incident_report": (
                "  Nginx returns 502 Bad Gateway. The upstream connection is refused.  "
            )
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["severity"] == "high"
    assert payload["category"] == "availability"
    assert payload["evidence_ids"] == ["KB-NGINX-502"]
    assert payload["read_only_checks"] == [
        "Inspect recent Nginx error-log entries for the failing upstream address and port."
    ]


def test_triage_endpoint_rejects_short_or_blank_reports() -> None:
    client = TestClient(create_app(make_agent()))

    short_response = client.post("/v1/triage", json={"incident_report": "too short"})
    blank_response = client.post("/v1/triage", json={"incident_report": " " * 25})

    assert short_response.status_code == 422
    assert blank_response.status_code == 422


def test_provider_failure_is_sanitised_and_returns_503() -> None:
    client = TestClient(create_app(make_agent(FailingProvider())))

    response = client.post(
        "/v1/triage",
        json={"incident_report": "Nginx returns 502 Bad Gateway after a recent deploy."},
    )

    assert response.status_code == 503
    assert "sensitive provider diagnostic detail" not in response.text
    assert response.json()["detail"] == (
        "Automated triage is temporarily unavailable; no diagnosis was produced"
    )


def test_triage_endpoint_rejects_unexpected_request_fields() -> None:
    client = TestClient(create_app(make_agent()))

    response = client.post(
        "/v1/triage",
        json={
            "incident_report": "Nginx returns 502 Bad Gateway after a recent deploy.",
            "execute_action": True,
        },
    )

    assert response.status_code == 422
