"""Standalone Telegram email collector for the NovaSkill task-2 sheet."""

import asyncio
import logging
import os
import re
from datetime import UTC, datetime
from urllib.parse import urlsplit

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message

from src.config import Settings
from src.infrastructure.google_sheets import (
    GoogleSheetsDeliveryError,
    GoogleSheetsWriter,
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
logger = logging.getLogger(__name__)


def is_email(value: str) -> bool:
    """Return whether the entire message is a plausible email address."""
    normalized = value.strip()
    return len(normalized) <= 254 and bool(EMAIL_RE.fullmatch(normalized))


def build_sheets_writer() -> GoogleSheetsWriter:
    """Load and validate the Apps Script endpoint from the private environment."""
    endpoint = os.getenv("GOOGLE_APPS_SCRIPT_URL", "").strip()
    secret = os.getenv("GOOGLE_APPS_SCRIPT_SECRET", "").strip()
    if not endpoint or not secret:
        raise RuntimeError(
            "Set GOOGLE_APPS_SCRIPT_URL and GOOGLE_APPS_SCRIPT_SECRET in .env."
        )
    try:
        parsed = urlsplit(endpoint)
        port = parsed.port
    except ValueError as exc:
        raise RuntimeError("GOOGLE_APPS_SCRIPT_URL must be a valid HTTPS URL.") from exc
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or not parsed.path.startswith("/macros/s/")
        or not parsed.path.endswith("/exec")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise RuntimeError(
            "GOOGLE_APPS_SCRIPT_URL must be an HTTPS Apps Script /macros/s/.../exec URL."
        )
    if not 32 <= len(secret) <= 256 or not secret.isascii():
        raise RuntimeError(
            "GOOGLE_APPS_SCRIPT_SECRET must contain 32-256 ASCII characters."
        )
    return GoogleSheetsWriter(endpoint, secret)


async def start(message: Message) -> None:
    await message.answer(
        "NovaSkill · Email collector\n\n"
        "Отправьте email отдельным сообщением — я добавлю его на лист «Задача 2».\n"
        "Не отправляйте пароли, коды подтверждения или платёжные данные."
    )


async def collect_email(message: Message, writer: GoogleSheetsWriter) -> None:
    email = (message.text or "").strip()
    if not is_email(email):
        await message.answer("Отправьте один корректный email отдельным сообщением.")
        return
    user = message.from_user
    if user is None:
        await message.answer("Не удалось определить отправителя. Email не сохранён.")
        return

    try:
        await writer.append_email(
            email=email,
            created_at=datetime.now(UTC).isoformat(),
            telegram_user_id=user.id,
            telegram_username=user.username,
            message_key=f"{message.chat.id}:{message.message_id}",
        )
    except GoogleSheetsDeliveryError:
        logger.warning("Google Sheets email append failed")
        await message.answer(
            "Не удалось записать email в таблицу. Проверьте подключение и отправьте адрес ещё раз."
        )
        return

    await message.answer("Готово! Email добавлен в Google Таблицу на лист «Задача 2».")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    settings = Settings.from_env()  # loads .env and validates BOT_TOKEN
    writer = build_sheets_writer()
    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.message.register(start, CommandStart())

    async def handle_email(message: Message) -> None:
        await collect_email(message, writer)

    dispatcher.message.register(handle_email, F.text)
    try:
        await dispatcher.start_polling(
            bot,
            allowed_updates=dispatcher.resolve_used_update_types(),
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
