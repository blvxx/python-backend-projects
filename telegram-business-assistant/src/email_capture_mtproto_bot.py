"""Telegram email collector using a Telegram MTProto proxy via Telethon."""

import asyncio
import logging
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Mapping

from telethon import TelegramClient, connection, events

from src.config import Settings
from src.email_capture_bot import build_sheets_writer, is_email
from src.infrastructure.google_sheets import GoogleSheetsDeliveryError

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MTProxyConfig:
    api_id: int
    api_hash: str
    host: str
    port: int
    secret: str


def load_mtproxy_config(environ: Mapping[str, str] | None = None) -> MTProxyConfig:
    """Read and validate Telegram API and MTProxy settings from the environment."""
    env = os.environ if environ is None else environ
    required = (
        "TELEGRAM_API_ID",
        "TELEGRAM_API_HASH",
        "MTPROXY_HOST",
        "MTPROXY_PORT",
        "MTPROXY_SECRET",
    )
    missing = [key for key in required if not env.get(key, "").strip()]
    if missing:
        raise RuntimeError(
            "Set these values in .env: " + ", ".join(missing)
        )

    try:
        api_id = int(env["TELEGRAM_API_ID"].strip())
        port = int(env["MTPROXY_PORT"].strip())
    except ValueError as exc:
        raise RuntimeError("TELEGRAM_API_ID and MTPROXY_PORT must be integers.") from exc

    api_hash = env["TELEGRAM_API_HASH"].strip()
    host = env["MTPROXY_HOST"].strip()
    secret = env["MTPROXY_SECRET"].strip()

    if api_id <= 0:
        raise RuntimeError("TELEGRAM_API_ID must be a positive integer.")
    if not re.fullmatch(r"[0-9a-fA-F]{32}", api_hash):
        raise RuntimeError("TELEGRAM_API_HASH must be a 32-character hexadecimal value.")
    if not 1 <= port <= 65535:
        raise RuntimeError("MTPROXY_PORT must be between 1 and 65535.")
    if (
        not host
        or "://" in host
        or any(char.isspace() for char in host)
        or "/" in host
    ):
        raise RuntimeError("MTPROXY_HOST must contain only the proxy hostname or IP.")
    if not secret.isascii() or any(char.isspace() for char in secret):
        raise RuntimeError("MTPROXY_SECRET must be a non-empty ASCII value without spaces.")

    return MTProxyConfig(
        api_id=api_id,
        api_hash=api_hash,
        host=host,
        port=port,
        secret=secret,
    )


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    app_settings = Settings.from_env()
    proxy = load_mtproxy_config()
    writer = build_sheets_writer()

    os.makedirs("data", exist_ok=True)
    client = TelegramClient(
        "data/novaskill-mtproxy-bot",
        proxy.api_id,
        proxy.api_hash,
        connection=connection.ConnectionTcpMTProxyRandomizedIntermediate,
        proxy=(proxy.host, proxy.port, proxy.secret),
    )

    @client.on(events.NewMessage(incoming=True))
    async def handle_incoming(event: events.NewMessage.Event) -> None:
        if not event.is_private:
            return

        message_text = (event.raw_text or "").strip()
        if message_text == "/start" or message_text.startswith("/start@"):
            await event.respond(
                "NovaSkill · Email collector\n\n"
                "Отправьте email отдельным сообщением — я добавлю его на лист «Задача 2».\n"
                "Не отправляйте пароли, коды подтверждения или платёжные данные."
            )
            return

        # Ignore other bot commands instead of treating them as email submissions.
        if not message_text or message_text.startswith("/"):
            return

        if not is_email(message_text):
            await event.respond("Отправьте один корректный email отдельным сообщением.")
            return

        sender = await event.get_sender()
        if sender is None or event.sender_id is None:
            await event.respond("Не удалось определить отправителя. Email не сохранён.")
            return

        try:
            await writer.append_email(
                email=message_text,
                created_at=datetime.now(UTC).isoformat(),
                telegram_user_id=event.sender_id,
                telegram_username=getattr(sender, "username", None),
                message_key=f"{event.chat_id}:{event.id}",
            )
        except GoogleSheetsDeliveryError:
            logger.warning("Google Sheets email append failed")
            await event.respond(
                "Не удалось записать email в таблицу. Проверьте подключение и отправьте адрес ещё раз."
            )
            return

        await event.respond("Готово! Email добавлен в Google Таблицу на лист «Задача 2».")

    try:
        await client.start(bot_token=app_settings.bot_token)
        logger.info("Telegram bot connected through the configured MTProto proxy")
        await client.run_until_disconnected()
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
