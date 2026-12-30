"""Building the HTML notification cards the owner sees."""

from __future__ import annotations

import html
from datetime import datetime, timezone

from aiogram.types import Chat, Message, User

from .i18n import has_text, t
from .storage import Snapshot


def esc(value: str | None) -> str:
    """Escape text that is injected into a Telegram HTML message."""
    return html.escape(value or "", quote=False)


def user_title(user: User | None) -> str:
    if user is None:
        return "—"
    name = " ".join(part for part in (user.first_name, user.last_name) if part).strip()
    if user.username:
        return f"{name} (@{user.username})" if name else f"@{user.username}"
    return name or str(user.id)


def chat_title(chat: Chat | None) -> str:
    if chat is None:
        return "—"
    if chat.title:
        return chat.title
    name = " ".join(part for part in (chat.first_name, chat.last_name) if part).strip()
    if chat.username:
        return f"{name} (@{chat.username})" if name else f"@{chat.username}"
    return name or str(chat.id)


def media_name(kind: str | None, language: str) -> str:
    if not kind:
        return ""
    key = f"media_{kind}"
    return t(language, key) if has_text(language, key) else kind


def _timestamp(value: int | float | datetime | None) -> str:
    if value is None:
        return "—"
    moment = (
        value if isinstance(value, datetime) else datetime.fromtimestamp(value, tz=timezone.utc)
    )
    return moment.astimezone().strftime("%d.%m.%Y %H:%M:%S")


def _quote(text: str | None) -> str:
    if not text:
        return ""
    return f"<blockquote expandable>{esc(text)}</blockquote>"


def _meta_lines(
    language: str, *, sender: str, chat: str, when: str, attachment: str | None = None
) -> list[str]:
    lines = [
        f"{t(language, 'from_label')}: {esc(sender)}",
        f"{t(language, 'chat_label')}: {esc(chat)}",
        f"{t(language, 'time_label')}: {when}",
    ]
    if attachment:
        lines.append(f"{t(language, 'attachment_label')}: {attachment}")
    return lines


def deleted_card(snapshot: Snapshot, language: str, chat_name: str) -> str:
    """Card shown when a message is deleted for both sides."""
    parts = [t(language, "deleted_header"), ""]
    parts += _meta_lines(
        language,
        sender=snapshot.sender_name or "—",
        chat=chat_name,
        when=_timestamp(snapshot.sent_at),
        attachment=media_name(snapshot.media_type, language) or None,
    )
    body = _quote(snapshot.text)
    if body:
        parts += ["", body]
    elif not snapshot.media_type:
        parts += ["", t(language, "no_content")]
    return "\n".join(parts)


def edited_card(old: Snapshot | None, new: Message, language: str) -> str:
    """Card showing the before and after versions of an edited message."""
    parts = [t(language, "edited_header"), ""]
    parts += _meta_lines(
        language,
        sender=user_title(new.from_user),
        chat=chat_title(new.chat),
        when=_timestamp(new.edit_date or new.date),
    )
    parts += ["", t(language, "old_version")]
    parts.append(_quote(old.text) if old is not None and old.text else t(language, "no_content"))
    parts += ["", t(language, "new_version"), _quote(new.text or new.caption)]
    return "\n".join(parts)


def once_card(message: Message, language: str, kind: str | None) -> str:
    """Card attached to a rescued view-once file."""
    parts = [t(language, "once_header"), ""]
    parts += _meta_lines(
        language,
        sender=user_title(message.from_user),
        chat=chat_title(message.chat),
        when=_timestamp(message.date),
        attachment=media_name(kind, language) or None,
    )
    if message.caption:
        parts += ["", _quote(message.caption)]
    return "\n".join(parts)
