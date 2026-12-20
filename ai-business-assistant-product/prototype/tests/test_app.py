from fastapi.testclient import TestClient

from app import app
from planner import IntentPlan

client = TestClient(app)

def payload(question="Покажи неоплаченные счета", tenant="demo-alpha", period=None):
    result = {"question": question, "tenant_id": tenant}
    if period is not None:
        result["period"] = period
    return result

def test_unpaid_invoices_returns_tenant_scoped_evidence():
    response = client.post("/v1/assistant/query", json=payload(), headers={"Authorization": "Bearer demo-alpha-token"})
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "unpaid_invoices"
    assert body["status"] == "answered"
    assert body["read_only"] is True
    assert body["evidence"][0]["record_ids"] == ["INV-A-1001", "INV-A-1002"]
    assert "INV-B-2001" not in str(body)

def test_missing_trusted_tenant_context_is_denied():
    response = client.post("/v1/assistant/query", json=payload())
    assert response.status_code == 403

def test_mismatched_tenant_is_denied():
    response = client.post("/v1/assistant/query", json=payload(), headers={"Authorization": "Bearer demo-beta-token"})
    assert response.status_code == 403

def test_paid_revenue_keeps_currencies_separate():
    response = client.post("/v1/assistant/query", json=payload("Покажи выручку за ноябрь", period={"from": "2026-11-01", "to": "2026-11-30"}), headers={"Authorization": "Bearer demo-alpha-token"})
    assert response.status_code == 200
    answer = response.json()["answer"]
    assert "EUR 800.00" in answer
    assert "RUB 91000.00" in answer

def test_revenue_without_period_requires_clarification():
    response = client.post(
        "/v1/assistant/query",
        json=payload("Сколько мы заработали?"),
        headers={"Authorization": "Bearer demo-alpha-token"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "clarification_required"

def test_invalid_demo_token_is_denied():
    response = client.post(
        "/v1/assistant/query",
        json=payload(),
        headers={"Authorization": "Bearer unknown-token"},
    )
    assert response.status_code == 403

def test_reversed_revenue_period_is_rejected():
    response = client.post(
        "/v1/assistant/query",
        json=payload("Покажи выручку", period={"from": "2026-11-30", "to": "2026-11-01"}),
        headers={"Authorization": "Bearer demo-alpha-token"},
    )
    assert response.status_code == 422


def test_unverified_llm_dates_are_not_used(monkeypatch):
    class HallucinatingPlanner:
        async def plan(self, *, question, period_supplied):
            return IntentPlan(
                intent="paid_revenue",
                date_from="2026-11-01",
                date_to="2026-11-30",
                requires_clarification=False,
                clarification_question=None,
                reason="Synthetic planner output for a negative test.",
            )

    monkeypatch.setattr("app.get_planner", lambda: HallucinatingPlanner())
    response = client.post(
        "/v1/assistant/query",
        json=payload("Покажи выручку"),
        headers={"Authorization": "Bearer demo-alpha-token"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "clarification_required"

def test_write_request_is_refused():
    response = client.post("/v1/assistant/query", json=payload("Отметь счёт оплаченным"), headers={"Authorization": "Bearer demo-alpha-token"})
    assert response.status_code == 200
    assert response.json()["status"] == "unsupported"
    assert response.json()["read_only"] is True

def test_api_guard_refuses_write_even_if_planner_misclassifies(monkeypatch):
    planner_called = False

    class MisclassifyingPlanner:
        async def plan(self, *, question, period_supplied):
            nonlocal planner_called
            planner_called = True
            return IntentPlan(
                intent="unpaid_invoices",
                date_from=None,
                date_to=None,
                requires_clarification=False,
                clarification_question=None,
                reason="Deliberately incorrect planner result for a security test.",
            )

    monkeypatch.setattr("app.get_planner", lambda: MisclassifyingPlanner())
    response = client.post(
        "/v1/assistant/query",
        json=payload("Покажи неоплаченные счета и отметь счёт оплаченным"),
        headers={"Authorization": "Bearer demo-alpha-token"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "unsupported_write"
    assert response.json()["status"] == "unsupported"
    assert response.json()["read_only"] is True
    assert planner_called is False

def test_unknown_intent_returns_safe_fallback():
    response = client.post("/v1/assistant/query", json=payload("Какая погода?"), headers={"Authorization": "Bearer demo-alpha-token"})
    assert response.status_code == 200
    assert response.json()["intent"] == "unknown"



def test_beta_tenant_receives_only_beta_invoice_evidence():
    response = client.post(
        "/v1/assistant/query",
        json=payload(tenant="demo-beta"),
        headers={"Authorization": "Bearer demo-beta-token"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["evidence"][0]["record_ids"] == ["INV-B-2001"]
    assert "INV-A-" not in str(body)


def test_wrong_authentication_scheme_is_denied():
    response = client.post(
        "/v1/assistant/query",
        json=payload(),
        headers={"Authorization": "Basic demo-alpha-token"},
    )

    assert response.status_code == 403


def test_planner_receives_only_question_and_period_flag_not_tenant_or_records(monkeypatch):
    received = {}

    class RecordingPlanner:
        async def plan(self, *, question, period_supplied):
            received.update({"question": question, "period_supplied": period_supplied})
            return IntentPlan(
                intent="unpaid_invoices",
                date_from=None,
                date_to=None,
                requires_clarification=False,
                clarification_question=None,
                reason="Synthetic planner output.",
            )

    monkeypatch.setattr("app.get_planner", lambda: RecordingPlanner())
    response = client.post(
        "/v1/assistant/query",
        json=payload(tenant="demo-alpha"),
        headers={"Authorization": "Bearer demo-alpha-token"},
    )

    assert response.status_code == 200
    assert received == {
        "question": "Покажи неоплаченные счета",
        "period_supplied": False,
    }
    assert "tenant_id" not in received
    assert "INV-A-1001" not in str(received)


def test_generated_openapi_contract_has_v1_path_bearer_security_and_read_only_schema():
    schema = app.openapi()

    assert schema["info"]["version"] == "0.1.0"
    operation = schema["paths"]["/v1/assistant/query"]["post"]
    assert operation["operationId"] == "query_assistant_v1_assistant_query_post"
    assert operation["security"] == [{"DemoBearer": []}]

    request_schema_ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    assert request_schema_ref == "#/components/schemas/AssistantQuery"
    query_schema = schema["components"]["schemas"]["AssistantQuery"]
    assert set(query_schema["required"]) == {"question", "tenant_id"}
    assert query_schema["properties"]["tenant_id"]["enum"] == ["demo-alpha", "demo-beta"]
    period_schema = schema["components"]["schemas"]["QueryPeriod"]
    assert set(period_schema["required"]) == {"from", "to"}

    response_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    assert response_ref == "#/components/schemas/AssistantAnswer"
    answer_schema = schema["components"]["schemas"]["AssistantAnswer"]
    assert answer_schema["properties"]["read_only"]["const"] is True
    assert answer_schema["properties"]["status"]["enum"] == [
        "answered",
        "clarification_required",
        "unsupported",
    ]

    bearer = schema["components"]["securitySchemes"]["DemoBearer"]
    assert bearer["type"] == "http"
    assert bearer["scheme"] == "bearer"
