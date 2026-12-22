import pytest

from src.email_capture_bot import build_sheets_writer, is_email
from src.infrastructure.google_sheets import GoogleSheetsWriter


def test_is_email_accepts_standalone_address():
    assert is_email("qa-demo@example.com")
    assert is_email("  qa-demo@example.com  ")


def test_is_email_rejects_non_address_and_long_value():
    assert not is_email("not-an-email")
    assert not is_email("person@example")
    assert not is_email("two@@example.com")
    assert not is_email("a" * 245 + "@example.com")


def test_build_sheets_writer_requires_both_configuration_values(monkeypatch):
    monkeypatch.delenv("GOOGLE_APPS_SCRIPT_URL", raising=False)
    monkeypatch.delenv("GOOGLE_APPS_SCRIPT_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="Set GOOGLE_APPS_SCRIPT_URL"):
        build_sheets_writer()


def test_build_sheets_writer_accepts_valid_configuration(monkeypatch):
    monkeypatch.setenv(
        "GOOGLE_APPS_SCRIPT_URL",
        "https://script.google.com/macros/s/test-deployment/exec",
    )
    monkeypatch.setenv("GOOGLE_APPS_SCRIPT_SECRET", "a" * 40)
    writer = build_sheets_writer()
    assert isinstance(writer, GoogleSheetsWriter)


@pytest.mark.parametrize(
    "url",
    [
        "http://script.google.com/macros/s/deployment/exec",
        "https://script.google.com/macros/s/deployment",
        "https://user:pass@script.google.com/macros/s/deployment/exec",
        "https://script.google.com/macros/s/deployment/exec?secret=bad",
    ],
)
def test_build_sheets_writer_rejects_unsafe_endpoint(monkeypatch, url):
    monkeypatch.setenv("GOOGLE_APPS_SCRIPT_URL", url)
    monkeypatch.setenv("GOOGLE_APPS_SCRIPT_SECRET", "a" * 40)
    with pytest.raises(RuntimeError, match="HTTPS Apps Script"):
        build_sheets_writer()


def test_build_sheets_writer_requires_long_ascii_secret(monkeypatch):
    monkeypatch.setenv(
        "GOOGLE_APPS_SCRIPT_URL",
        "https://script.google.com/macros/s/test-deployment/exec",
    )
    monkeypatch.setenv("GOOGLE_APPS_SCRIPT_SECRET", "short")
    with pytest.raises(RuntimeError, match="32-256 ASCII"):
        build_sheets_writer()
