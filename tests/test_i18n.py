from __future__ import annotations

from relict.i18n import DEFAULT_LANGUAGE, RU, has_text, next_language, t


def test_default_language_is_russian() -> None:
    assert DEFAULT_LANGUAGE == "ru"


def test_translation_and_fallback() -> None:
    assert t("en", "deleted_header").startswith("🗑")
    assert "Удалённое" in t("ru", "deleted_header")
    assert "Удалённое" in t("xx", "deleted_header")
    assert t("ru", "does_not_exist") == "does_not_exist"


def test_format_arguments() -> None:
    assert t("en", "purged", count=2, files=1) == "🧹 Snapshots removed: 2, cached files: 1."


def test_next_language_cycles() -> None:
    assert next_language("ru") == "en"
    assert next_language("en") == "ru"
    assert next_language("xx") == "ru"


def test_has_text() -> None:
    assert has_text("en", "media_photo") is True
    assert has_text("en", "not_a_key") is False
    assert set(RU) == set(RU)
