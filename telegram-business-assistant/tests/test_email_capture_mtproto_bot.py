import pytest

from src.email_capture_mtproto_bot import load_mtproxy_config, MTProxyConfig


VALID_ENV = {
    "TELEGRAM_API_ID": "123456",
    "TELEGRAM_API_HASH": "a" * 32,
    "MTPROXY_HOST": "proxy.example.com",
    "MTPROXY_PORT": "443",
    "MTPROXY_SECRET": "0123456789abcdef0123456789abcdef",
}


def test_load_mtproxy_config_accepts_valid_values():
    config = load_mtproxy_config(VALID_ENV)

    assert config == MTProxyConfig(
        api_id=123456,
        api_hash="a" * 32,
        host="proxy.example.com",
        port=443,
        secret="0123456789abcdef0123456789abcdef",
    )


def test_load_mtproxy_config_reports_missing_values():
    with pytest.raises(RuntimeError, match="TELEGRAM_API_ID"):
        load_mtproxy_config({})


@pytest.mark.parametrize("port", ["0", "65536", "not-a-port"])
def test_load_mtproxy_config_rejects_invalid_port(port):
    env = {**VALID_ENV, "MTPROXY_PORT": port}

    with pytest.raises(RuntimeError, match="MTPROXY_PORT"):
        load_mtproxy_config(env)


@pytest.mark.parametrize("api_hash", ["short", "z" * 32, ""])
def test_load_mtproxy_config_rejects_invalid_api_hash(api_hash):
    env = {**VALID_ENV, "TELEGRAM_API_HASH": api_hash}

    with pytest.raises(RuntimeError, match="TELEGRAM_API_HASH"):
        load_mtproxy_config(env)


def test_load_mtproxy_config_rejects_url_instead_of_proxy_host():
    env = {**VALID_ENV, "MTPROXY_HOST": "https://proxy.example.com"}

    with pytest.raises(RuntimeError, match="MTPROXY_HOST"):
        load_mtproxy_config(env)
