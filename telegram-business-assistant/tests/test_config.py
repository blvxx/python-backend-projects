"""Configuration contract tests for horizontally-scalable deployment mode."""

import pytest

from src.config import Settings


def test_webhook_mode_requires_postgres_and_redis(monkeypatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("BOT_MODE", "webhook")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("WEBHOOK_BASE_URL", "https://bot.example.com")
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")

    with pytest.raises(ValueError, match="PostgreSQL"):
        Settings.from_env()


def test_webhook_mode_requires_public_https_endpoint(monkeypatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("BOT_MODE", "webhook")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://assistant:secret@localhost:5432/assistant"
    )
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("WEBHOOK_BASE_URL", "http://bot.example.com")
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")

    with pytest.raises(ValueError, match="HTTPS"):
        Settings.from_env()



def test_koyeb_domain_is_used_when_webhook_url_is_not_set(monkeypatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("BOT_MODE", "webhook")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://assistant:secret@localhost:5432/assistant"
    )
    monkeypatch.setenv("REDIS_URL", "rediss://default:secret@redis.example.com:6379")
    monkeypatch.delenv("WEBHOOK_BASE_URL", raising=False)
    monkeypatch.setenv("KOYEB_PUBLIC_DOMAIN", "bot-demo-org.koyeb.app")
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
    monkeypatch.delenv("WEB_SERVER_PORT", raising=False)
    monkeypatch.setenv("PORT", "8080")

    settings = Settings.from_env()

    assert settings.webhook_base_url == "https://bot-demo-org.koyeb.app"
    assert settings.web_server_port == 8080


def test_explicit_webhook_url_and_port_override_platform_defaults(monkeypatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("BOT_MODE", "webhook")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://assistant:secret@localhost:5432/assistant"
    )
    monkeypatch.setenv("REDIS_URL", "rediss://default:secret@redis.example.com:6379")
    monkeypatch.setenv("WEBHOOK_BASE_URL", "https://custom.example.com/")
    monkeypatch.setenv("KOYEB_PUBLIC_DOMAIN", "bot-demo-org.koyeb.app")
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
    monkeypatch.setenv("WEB_SERVER_PORT", "9090")
    monkeypatch.setenv("PORT", "8080")

    settings = Settings.from_env()

    assert settings.webhook_base_url == "https://custom.example.com"
    assert settings.web_server_port == 9090



def _configure_valid_webhook(monkeypatch, **overrides) -> None:
    values = {
        "BOT_TOKEN": "test-token",
        "BOT_MODE": "webhook",
        "DATABASE_URL": "postgresql://assistant:secret@localhost:5432/assistant",
        "REDIS_URL": "rediss://default:secret@redis.example.com:6379",
        "WEBHOOK_BASE_URL": "https://bot.example.com",
        "WEBHOOK_SECRET": "test-secret",
        "WEBHOOK_PATH": "/telegram/webhook",
    }
    values.update(overrides)
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def test_webhook_accepts_valid_origin_path_and_maximum_secret(monkeypatch) -> None:
    _configure_valid_webhook(
        monkeypatch,
        WEBHOOK_BASE_URL="https://bot.example.com:8443",
        WEBHOOK_PATH="/telegram/private_hook-01",
        WEBHOOK_SECRET="A" * 256,
    )

    settings = Settings.from_env()

    assert settings.webhook_base_url == "https://bot.example.com:8443"
    assert settings.webhook_path == "/telegram/private_hook-01"
    assert settings.webhook_secret == "A" * 256


@pytest.mark.parametrize(
    "base_url",
    [
        "http://bot.example.com",
        "https://",
        "https://user:password@bot.example.com",
        "https://bot.example.com/webhook",
        "https://bot.example.com?token=secret",
        "https://bot.example.com#fragment",
        "https://bot.example.com:70000",
        "https://bot example.com",
    ],
)
def test_webhook_rejects_non_origin_base_urls(monkeypatch, base_url: str) -> None:
    _configure_valid_webhook(monkeypatch, WEBHOOK_BASE_URL=base_url)

    with pytest.raises(ValueError, match="WEBHOOK_BASE_URL"):
        Settings.from_env()


@pytest.mark.parametrize(
    "webhook_path",
    [
        "telegram/webhook",
        "//other.example/webhook",
        "/telegram/webhook?debug=1",
        "/telegram/webhook#fragment",
        "/telegram/../healthz",
        "/telegram/%2e%2e/healthz",
        "/telegram//webhook",
        "/telegram/webhook/",
        "/healthz",
        "/readyz",
        "/metrics",
        "/telegram\\\\webhook",
        "/" + "a" * 200,
    ],
)
def test_webhook_rejects_ambiguous_or_reserved_paths(monkeypatch, webhook_path: str) -> None:
    _configure_valid_webhook(monkeypatch, WEBHOOK_PATH=webhook_path)

    with pytest.raises(ValueError, match="WEBHOOK_PATH"):
        Settings.from_env()


@pytest.mark.parametrize(
    "secret",
    [
        "contains spaces",
        "секрет",
        "secret!",
        "s" * 257,
    ],
)
def test_webhook_rejects_secrets_outside_ascii_contract(monkeypatch, secret: str) -> None:
    _configure_valid_webhook(monkeypatch, WEBHOOK_SECRET=secret)

    with pytest.raises(ValueError, match="WEBHOOK_SECRET"):
        Settings.from_env()


@pytest.mark.parametrize("secret", ["a", "A" * 256, "A_1-"])
def test_webhook_accepts_secrets_inside_ascii_contract(monkeypatch, secret: str) -> None:
    _configure_valid_webhook(monkeypatch, WEBHOOK_SECRET=secret)

    settings = Settings.from_env()

    assert settings.webhook_secret == secret
