"""Append validated Telegram email submissions to a Google Apps Script endpoint."""

import asyncio
from typing import Any

import aiohttp


class GoogleSheetsDeliveryError(RuntimeError):
    """Raised when Google Apps Script cannot confirm a row append."""


class GoogleSheetsWriter:
    """Small outbound adapter; sheet access stays behind a signed Apps Script URL."""

    def __init__(self, endpoint_url: str, secret: str, timeout_seconds: float = 12.0) -> None:
        self._endpoint_url = endpoint_url
        self._secret = secret
        self._timeout_seconds = timeout_seconds

    async def append_email(
        self,
        *,
        email: str,
        created_at: str,
        telegram_user_id: int,
        telegram_username: str | None,
        message_key: str,
    ) -> dict[str, Any]:
        payload = {
            "secret": self._secret,
            "email": email,
            "created_at": created_at,
            "telegram_user_id": telegram_user_id,
            "telegram_username": telegram_username or "",
            "message_key": message_key,
        }
        timeout = aiohttp.ClientTimeout(total=self._timeout_seconds)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    self._endpoint_url,
                    json=payload,
                    allow_redirects=True,
                ) as response:
                    response.raise_for_status()
                    result = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise GoogleSheetsDeliveryError("Google Sheets delivery failed") from exc

        if not isinstance(result, dict) or result.get("ok") is not True:
            raise GoogleSheetsDeliveryError("Google Apps Script did not confirm the append")
        return result
