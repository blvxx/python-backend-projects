from src.api import create_app
from src.agent import CaseTriageAgent
from src.knowledge import KnowledgeBase
from src.schemas import Category, Severity, SupportTriageResult


class ContractProvider:
    async def analyze(self, *, incident_report: str, retrieved_context: str):
        return SupportTriageResult(
            severity=Severity.MEDIUM,
            category=Category.UNKNOWN,
            summary="Contract-only test result.",
            root_cause_hypotheses=[],
            read_only_checks=[],
            customer_reply_draft="A support engineer will review this incident.",
            escalation_required=True,
            confidence=0.0,
            evidence_ids=[],
        )


def openapi_schema() -> dict:
    from pathlib import Path

    knowledge = KnowledgeBase.from_json(
        Path(__file__).resolve().parents[1] / "knowledge_base" / "runbooks.json"
    )
    app = create_app(CaseTriageAgent(knowledge, ContractProvider()))
    return app.openapi()


def component(schema: dict, reference: str) -> dict:
    prefix = "#/components/schemas/"
    assert reference.startswith(prefix)
    return schema["components"]["schemas"][reference.removeprefix(prefix)]


def test_openapi_exposes_expected_health_and_triage_routes() -> None:
    schema = openapi_schema()
    paths = schema["paths"]

    assert "get" in paths["/health/live"]
    assert "get" in paths["/health/ready"]
    assert "post" in paths["/v1/triage"]


def test_triage_request_schema_enforces_bounded_strict_input() -> None:
    schema = openapi_schema()
    operation = schema["paths"]["/v1/triage"]["post"]
    request_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    request_schema = component(schema, request_ref)
    report = request_schema["properties"]["incident_report"]

    assert request_schema["additionalProperties"] is False
    assert request_schema["required"] == ["incident_report"]
    assert report["type"] == "string"
    assert report["minLength"] == 20
    assert report["maxLength"] == 8000


def test_triage_response_schema_contains_all_review_fields() -> None:
    schema = openapi_schema()
    operation = schema["paths"]["/v1/triage"]["post"]
    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    response_schema = component(schema, response_ref)

    expected_fields = {
        "severity",
        "category",
        "summary",
        "root_cause_hypotheses",
        "read_only_checks",
        "customer_reply_draft",
        "escalation_required",
        "confidence",
        "evidence_ids",
    }
    assert set(response_schema["properties"]) == expected_fields
    assert response_schema["additionalProperties"] is False
    assert response_schema["properties"]["confidence"]["minimum"] == 0.0
    assert response_schema["properties"]["confidence"]["maximum"] == 1.0


def test_openapi_documents_validation_and_provider_failure_statuses() -> None:
    schema = openapi_schema()
    triage_responses = schema["paths"]["/v1/triage"]["post"]["responses"]
    readiness_responses = schema["paths"]["/health/ready"]["get"]["responses"]

    assert "200" in triage_responses
    assert "422" in triage_responses
    assert "503" in triage_responses
    assert "503" in readiness_responses
