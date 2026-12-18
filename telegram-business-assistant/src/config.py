"""Environment-based application settings."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


_WEBHOOK_PATH_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/_-"
)
_WEBHOOK_SECRET_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-"
)
_RESERVED_WEBHOOK_PATHS = {"/healthz", "/readyz", "/metrics"}


def _validate_webhook_base_url(value: str) -> None:
    from urllib.parse import urlsplit

    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("WEBHOOK_BASE_URL must be a valid HTTPS origin") from exc

    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or any(char.isspace() or ord(char) < 33 for char in parsed.netloc)
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise ValueError(
            "WEBHOOK_BASE_URL must be an HTTPS origin without credentials, path, query or fragment"
        )


def _validate_webhook_path(value: str) -> None:
    if (
        not value.startswith("/")
        or not 2 <= len(value) <= 200
        or not value.isascii()
        or any(char not in _WEBHOOK_PATH_CHARACTERS for char in value)
        or "//" in value
        or value.endswith("/")
        or value in _RESERVED_WEBHOOK_PATHS
        or any(segment in {".", ".."} for segment in value.split("/"))
    ):
        raise ValueError(
            "WEBHOOK_PATH must be a safe absolute path (1-200 ASCII letters, digits, '_' or '-')"
        )


def _optional_int(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer Telegram ID") from exc


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    database_path: str = "data/leads.sqlite3"
    admin_chat_id: int | None = None
    admin_user_id: int | None = None
    database_url: str | None = None
    redis_url: str | None = None
    bot_mode: str = "polling"
    webhook_base_url: str | None = None
    webhook_secret: str | None = None
    webhook_path: str = "/telegram/webhook"
    web_server_host: str = "0.0.0.0"
    web_server_port: int = 8080
    fsm_state_ttl_seconds: int = 86400

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "BOT_TOKEN is missing. Copy .env.example to .env and add your token."
            )

        database_url = os.getenv("DATABASE_URL", "").strip() or None
        redis_url = os.getenv("REDIS_URL", "").strip() or None
        bot_mode = os.getenv("BOT_MODE", "polling").strip().lower()
        if bot_mode not in {"polling", "webhook"}:
            raise ValueError("BOT_MODE must be either 'polling' or 'webhook'")

        configured_webhook_url = os.getenv("WEBHOOK_BASE_URL", "").strip().rstrip("/")
        koyeb_public_domain = os.getenv("KOYEB_PUBLIC_DOMAIN", "").strip().rstrip("/")
        if configured_webhook_url:
            webhook_base_url = configured_webhook_url
        elif koyeb_public_domain:
            # Koyeb exposes its generated public domain without a URL scheme.
            webhook_base_url = (
                koyeb_public_domain
                if koyeb_public_domain.startswith(("http://", "https://"))
                else f"https://{koyeb_public_domain}"
            )
        else:
            webhook_base_url = None
        webhook_secret = os.getenv("WEBHOOK_SECRET", "").strip() or None
        webhook_path = os.getenv("WEBHOOK_PATH", "/telegram/webhook").strip()
        _validate_webhook_path(webhook_path)

        if bot_mode == "webhook":
            if not database_url or not database_url.startswith(
                ("postgres://", "postgresql://")
            ):
                raise ValueError("Webhook/multi-replica mode requires PostgreSQL DATABASE_URL")
            if not redis_url:
                raise ValueError("Webhook/multi-replica mode requires REDIS_URL")
            if not webhook_base_url:
                raise ValueError("Webhook mode requires an HTTPS WEBHOOK_BASE_URL")
            _validate_webhook_base_url(webhook_base_url)
            if (
                not webhook_secret
                or not 1 <= len(webhook_secret) <= 256
                or not webhook_secret.isascii()
                or any(char not in _WEBHOOK_SECRET_CHARACTERS for char in webhook_secret)
            ):
                raise ValueError(
                    "WEBHOOK_SECRET must contain 1-256 ASCII letters, digits, '_' or '-'"
                )

        port = int(os.getenv("WEB_SERVER_PORT", "").strip() or os.getenv("PORT", "8080").strip())
        if not 1 <= port <= 65535:
            raise ValueError("WEB_SERVER_PORT must be between 1 and 65535")

        state_ttl = int(os.getenv("FSM_STATE_TTL_SECONDS", "86400"))
        if state_ttl < 60:
            raise ValueError("FSM_STATE_TTL_SECONDS must be at least 60")

        return cls(
            bot_token=token,
            database_path=os.getenv("DATABASE_PATH", "data/leads.sqlite3").strip(),
            admin_chat_id=_optional_int("ADMIN_CHAT_ID"),
            admin_user_id=_optional_int("ADMIN_USER_ID"),
            database_url=database_url,
            redis_url=redis_url,
            bot_mode=bot_mode,
            webhook_base_url=webhook_base_url,
            webhook_secret=webhook_secret,
            webhook_path=webhook_path,
            web_server_host=os.getenv("WEB_SERVER_HOST", "0.0.0.0").strip(),
            web_server_port=port,
            fsm_state_ttl_seconds=state_ttl,
        )
