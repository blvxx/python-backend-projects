import asyncio
from types import SimpleNamespace

import pytest

from src.provider import AgentProviderError, AgentRefusal, OpenAITriageProvider
from src.schemas import SupportTriageResult


class FakeResponses:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.kwargs = None

    async def parse(self, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def response_message(content_type, **attributes):
    return SimpleNamespace(
        type="message",
        content=[SimpleNamespace(type=content_type, **attributes)],
    )


def test_provider_maps_explicit_refusal_to_agent_refusal():
    responses = FakeResponses(
        response=SimpleNamespace(
            status="completed",
            output_parsed=None,
            output=[response_message("refusal", refusal="Policy refusal")],
        )
    )
    provider = OpenAITriageProvider(
        api_key="not-used",
        model="fake-model",
        client=SimpleNamespace(responses=responses),
    )

    with pytest.raises(AgentRefusal):
        asyncio.run(provider.analyze(
            incident_report="Synthetic incident report with no credentials.",
            retrieved_context="No current evidence found.",
        ))

    assert responses.kwargs["text_format"] is SupportTriageResult
    assert "tools" not in responses.kwargs


def test_provider_rejects_non_completed_response():
    responses = FakeResponses(
        response=SimpleNamespace(status="incomplete", output_parsed=None, output=[])
    )
    provider = OpenAITriageProvider(
        api_key="not-used",
        model="fake-model",
        client=SimpleNamespace(responses=responses),
    )

    with pytest.raises(AgentProviderError, match="non-completed"):
        asyncio.run(provider.analyze(
            incident_report="Synthetic incident report with no credentials.",
            retrieved_context="Synthetic context.",
        ))


def test_provider_sanitizes_transport_errors():
    responses = FakeResponses(error=RuntimeError("secret transport detail"))
    provider = OpenAITriageProvider(
        api_key="not-used",
        model="fake-model",
        client=SimpleNamespace(responses=responses),
    )

    with pytest.raises(AgentProviderError, match="request failed") as error:
        asyncio.run(provider.analyze(
            incident_report="Synthetic incident report with no credentials.",
            retrieved_context="Synthetic context.",
        ))

    assert "secret transport detail" not in str(error.value)
