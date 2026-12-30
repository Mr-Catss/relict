"""Runtime configuration, read from the environment or a local ``.env`` file."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .i18n import t

TOKEN_PATTERN = re.compile(r"^\d+:[A-Za-z0-9_-]{20,}$")
LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})


class ConfigError(Exception):
    """Configuration that cannot be used to start the bot."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    bot_token: SecretStr = Field(..., alias="BOT_TOKEN")
    proxy_url: str | None = Field(None, alias="PROXY_URL")

    db_path: Path = Field(Path("data/relict.db"), alias="DB_PATH")
    media_dir: Path = Field(Path("data/media"), alias="MEDIA_DIR")

    cache_media: bool = Field(False, alias="CACHE_MEDIA")
    max_cache_file_mb: int = Field(20, alias="MAX_CACHE_FILE_MB")

    retention_days: int = Field(14, alias="RETENTION_DAYS")
    cleanup_interval_minutes: int = Field(60, alias="CLEANUP_INTERVAL_MINUTES")

    log_level: str = Field("INFO", alias="LOG_LEVEL")

    @field_validator("bot_token")
    @classmethod
    def check_token(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw:
            raise ValueError(t("ru", "config_token_missing"))
        if raw.startswith("123456:"):
            raise ValueError(t("ru", "config_token_placeholder"))
        if not TOKEN_PATTERN.fullmatch(raw):
            raise ValueError(t("ru", "config_token_invalid"))
        return SecretStr(raw)

    @field_validator("proxy_url")
    @classmethod
    def check_proxy(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        proxy = value.strip()
        if not re.match(r"^https?://", proxy):
            raise ValueError(t("ru", "config_proxy_invalid"))
        return proxy

    @field_validator("max_cache_file_mb")
    @classmethod
    def check_max_cache(cls, value: int) -> int:
        if value <= 0:
            raise ValueError(t("ru", "config_positive", name="MAX_CACHE_FILE_MB"))
        return value

    @field_validator("retention_days")
    @classmethod
    def check_retention(cls, value: int) -> int:
        if value < 0:
            raise ValueError(t("ru", "config_retention"))
        return value

    @field_validator("cleanup_interval_minutes")
    @classmethod
    def check_interval(cls, value: int) -> int:
        if value < 1:
            raise ValueError(t("ru", "config_interval"))
        return value

    @field_validator("log_level")
    @classmethod
    def check_log_level(cls, value: str) -> str:
        level = value.strip().upper()
        if level not in LOG_LEVELS:
            raise ValueError(t("ru", "config_log_level"))
        return level

    @property
    def max_cache_file_bytes(self) -> int:
        return self.max_cache_file_mb * 1024 * 1024

    def ensure_dirs(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)


def _format_errors(errors: list[Any]) -> str:
    parts: list[str] = []
    for error in errors:
        location = ".".join(str(part) for part in error.get("loc", ()))
        if location.lower() == "bot_token" and error.get("type") == "missing":
            parts.append(t("ru", "config_token_missing"))
            continue
        parts.append(f"{location or 'config'}: {error.get('msg', 'invalid value')}")
    return "; ".join(parts)


def load_settings() -> Settings:
    """Load and validate settings, raising :class:`ConfigError` on bad input."""
    try:
        settings = Settings()  # type: ignore[call-arg]
    except ValidationError as exc:
        raise ConfigError(t("ru", "config_error", details=_format_errors(exc.errors()))) from exc
    try:
        settings.ensure_dirs()
    except OSError as exc:
        raise ConfigError(t("ru", "config_error", details=str(exc))) from exc
    return settings
