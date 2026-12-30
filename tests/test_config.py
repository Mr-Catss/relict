from __future__ import annotations

from pathlib import Path

import pytest

from relict.config import ConfigError, load_settings

VALID_TOKEN = "123456789:AA" + "b" * 30


@pytest.fixture(autouse=True)
def isolated_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # Do not let a developer's real .env leak into the test suite.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "db" / "relict.db"))
    monkeypatch.setenv("MEDIA_DIR", str(tmp_path / "media"))


def test_valid_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", VALID_TOKEN)
    settings = load_settings()
    assert settings.bot_token.get_secret_value() == VALID_TOKEN
    assert settings.max_cache_file_bytes == 20 * 1024 * 1024
    assert settings.log_level == "INFO"


def test_proxy_url_is_optional_and_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", VALID_TOKEN)
    monkeypatch.delenv("PROXY_URL", raising=False)
    assert load_settings().proxy_url is None

    monkeypatch.setenv("PROXY_URL", " http://127.0.0.1:3067 ")
    assert load_settings().proxy_url == "http://127.0.0.1:3067"


def test_socks_proxy_is_rejected_with_a_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", VALID_TOKEN)
    monkeypatch.setenv("PROXY_URL", "socks5://127.0.0.1:3065")
    with pytest.raises(ConfigError, match="PROXY_URL"):
        load_settings()


def test_missing_token_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    with pytest.raises(ConfigError, match="BOT_TOKEN"):
        load_settings()


def test_placeholder_token_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11")
    with pytest.raises(ConfigError, match="BOT_TOKEN"):
        load_settings()


def test_invalid_retention_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", VALID_TOKEN)
    monkeypatch.setenv("RETENTION_DAYS", "-1")
    with pytest.raises(ConfigError, match="RETENTION_DAYS"):
        load_settings()


def test_invalid_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", VALID_TOKEN)
    monkeypatch.setenv("LOG_LEVEL", "verbose")
    with pytest.raises(ConfigError, match="LOG_LEVEL"):
        load_settings()
