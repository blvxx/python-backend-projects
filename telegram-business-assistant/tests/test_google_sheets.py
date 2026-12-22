import pytest

from src.infrastructure.google_sheets import (
    GoogleSheetsDeliveryError,
    GoogleSheetsWriter,
)


class FakeResponse:
    def __init__(self, data, status_error=None):
        self.data = data
        self.status_error = status_error

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    async def json(self, content_type=None):
        return self.data


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.request = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def post(self, url, *, json, allow_redirects):
        self.request = {"url": url, "json": json, "allow_redirects": allow_redirects}
        return self.response


@pytest.mark.asyncio
async def test_google_sheets_writer_posts_secret_and_idempotency_key(monkeypatch):
    session = FakeSession(FakeResponse({"ok": True, "duplicate": False}))
    monkeypatch.setattr(
        "src.infrastructure.google_sheets.aiohttp.ClientSession",
        lambda timeout: session,
    )
    writer = GoogleSheetsWriter(
        "https://script.google.com/macros/s/demo/exec",
        "a-very-long-test-secret-value",
    )

    result = await writer.append_email(
        email="qa-demo@example.com",
        created_at="2026-12-22T10:00:00+00:00",
        telegram_user_id=1234,
        telegram_username="demo_user",
        message_key="100:200",
    )

    assert result == {"ok": True, "duplicate": False}
    assert session.request["url"].endswith("/exec")
    assert session.request["allow_redirects"] is True
    assert session.request["json"]["secret"] == "a-very-long-test-secret-value"
    assert session.request["json"]["email"] == "qa-demo@example.com"
    assert session.request["json"]["message_key"] == "100:200"


@pytest.mark.asyncio
async def test_google_sheets_writer_rejects_unconfirmed_append(monkeypatch):
    session = FakeSession(FakeResponse({"ok": False, "error": "unauthorized"}))
    monkeypatch.setattr(
        "src.infrastructure.google_sheets.aiohttp.ClientSession",
        lambda timeout: session,
    )
    writer = GoogleSheetsWriter(
        "https://script.google.com/macros/s/demo/exec",
        "a-very-long-test-secret-value",
    )

    with pytest.raises(GoogleSheetsDeliveryError):
        await writer.append_email(
            email="qa-demo@example.com",
            created_at="2026-12-22T10:00:00+00:00",
            telegram_user_id=1234,
            telegram_username=None,
            message_key="100:201",
        )
