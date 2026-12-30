"""Everything that arrives through a Telegram Business connection.

Four updates matter here: connection changes, new messages, edits and deletions.
Deletions carry ids only, which is why every message is snapshotted on arrival.
"""

from __future__ import annotations

import logging

from aiogram import Bot, Router
from aiogram.types import BusinessConnection, BusinessMessagesDeleted, Message

from ..capture import capture_message
from ..config import Settings
from ..i18n import t
from ..janitor import cleanup_orphaned_files
from ..media import extract_media, is_one_time, send_media
from ..render import chat_title, deleted_card, edited_card, once_card
from ..storage import Connection, Prefs, Snapshot, Storage

log = logging.getLogger(__name__)

router = Router(name="business")

# Telegram caps captions at 1024 characters; longer cards go as a separate message.
CAPTION_LIMIT = 1024


@router.business_connection()
async def on_connection(event: BusinessConnection, bot: Bot, storage: Storage) -> None:
    rights = event.rights
    connection = Connection(
        connection_id=event.id,
        owner_id=event.user.id,
        owner_chat_id=event.user_chat_id,
        is_enabled=event.is_enabled,
        can_read=bool(getattr(rights, "can_read_messages", False)),
        can_delete_sent=bool(getattr(rights, "can_delete_sent_messages", False)),
    )
    await storage.save_connection(connection)
    prefs = await storage.get_prefs(connection.owner_id)

    if not event.is_enabled:
        await storage.disable_connection(event.id)
        result = await storage.forget_owner(connection.owner_id)
        await cleanup_orphaned_files(storage, result.files)
        await bot.send_message(connection.owner_chat_id, t(prefs.language, "disconnected"))
        return

    await bot.send_message(connection.owner_chat_id, t(prefs.language, "connected"))
    if not connection.can_read:
        await bot.send_message(connection.owner_chat_id, t(prefs.language, "no_read_right"))


@router.business_message()
async def on_business_message(
    message: Message, bot: Bot, storage: Storage, settings: Settings
) -> None:
    connection = await _resolve(storage, message.business_connection_id)
    if connection is None:
        return
    arrived_media = extract_media(message)
    if arrived_media is not None:
        log.info(
            "business media arrived: msg=%s chat=%s kind=%s from=%s one_time_flag=%s",
            message.message_id,
            message.chat.id,
            arrived_media.kind,
            message.from_user.id if message.from_user else None,
            is_one_time(message),
        )
    _log_looks_like_reply(message, connection)
    prefs = await storage.get_prefs(connection.owner_id)
    # Self-destructing files can only be downloaded before they are opened, so
    # cache every incoming media item while one-time rescue is enabled.
    await capture_message(
        bot,
        storage,
        settings,
        message,
        connection,
        cache=settings.cache_media or prefs.capture_once,
    )
    await _maybe_rescue_one_time(message, bot, storage, connection, prefs)


def _log_looks_like_reply(message: Message, connection: Connection) -> None:
    """Cheap, always-on diagnostic for view-once troubleshooting."""
    original = message.reply_to_message
    if original is None:
        return
    is_owner = bool(message.from_user and message.from_user.id == connection.owner_id)
    log.info(
        "business reply: from=%s owner=%s replied_msg_id=%s original_media=%s original_extra=%s",
        message.from_user.id if message.from_user else None,
        is_owner,
        original.message_id,
        extract_media(original) is not None,
        _extra_flags_preview(original),
    )


def _extra_flags_preview(message: Message) -> dict[str, object]:
    extra = getattr(message, "model_extra", None) or {}
    return {key: extra[key] for key in extra if isinstance(extra[key], (bool, int, str))}


@router.edited_business_message()
async def on_edited_business_message(
    message: Message, bot: Bot, storage: Storage, settings: Settings
) -> None:
    connection = await _resolve(storage, message.business_connection_id)
    if connection is None:
        return

    old = await storage.get_snapshot(connection.connection_id, message.chat.id, message.message_id)
    # Re-snapshot first: even with alerts off a later deletion shows current text.
    await capture_message(bot, storage, settings, message, connection)

    prefs = await storage.get_prefs(connection.owner_id)
    if not prefs.notify_edited:
        return
    is_own = bool(message.from_user and message.from_user.id == connection.owner_id)
    if is_own and not prefs.include_own:
        return
    if old is not None and (old.text or None) == (message.text or message.caption or None):
        return  # media-only edit with identical text: nothing to compare

    await bot.send_message(
        connection.owner_chat_id,
        edited_card(old, message, prefs.language),
        parse_mode="HTML",
    )


@router.deleted_business_messages()
async def on_deleted_business_messages(
    event: BusinessMessagesDeleted, bot: Bot, storage: Storage
) -> None:
    connection = await _resolve(storage, event.business_connection_id)
    if connection is None:
        return

    prefs = await storage.get_prefs(connection.owner_id)
    snapshots = await storage.pop_snapshots(
        connection.connection_id, event.chat.id, list(event.message_ids)
    )
    if not prefs.notify_deleted:
        return

    chat_name = chat_title(event.chat)
    for snapshot in snapshots:
        if snapshot.is_outgoing and not prefs.include_own:
            continue
        await _deliver(bot, connection.owner_chat_id, snapshot, prefs.language, chat_name)

    # Snapshots are gone now, so their cached files are nobody's property.
    stale = [item.file_path for item in snapshots if item.file_path]
    if stale:
        await cleanup_orphaned_files(storage, stale)


# ------------------------------------------------------------------------ helpers


async def _resolve(storage: Storage, connection_id: str | None) -> Connection | None:
    if not connection_id:
        return None
    connection = await storage.get_connection(connection_id)
    if connection is None or not connection.is_enabled:
        log.debug("update from unknown or disabled connection %s", connection_id)
        return None
    return connection


async def _deliver(
    bot: Bot, chat_id: int, snapshot: Snapshot, language: str, chat_name: str
) -> None:
    """Send one deletion card, with the media attached when it exists."""
    card = deleted_card(snapshot, language, chat_name)

    if snapshot.media_type:
        caption = card if len(card) <= CAPTION_LIMIT else None
        sent = await send_media(
            bot,
            chat_id,
            kind=snapshot.media_type,
            file_id=None if snapshot.file_path else snapshot.file_id,
            file_path=snapshot.file_path,
            caption=caption,
        )
        if sent is not None:
            if caption is None:
                await bot.send_message(chat_id, card, parse_mode="HTML")
            return
        card = f"{card}\n\n{t(language, 'media_lost')}"

    await bot.send_message(chat_id, card, parse_mode="HTML")


async def _maybe_rescue_one_time(
    message: Message,
    bot: Bot,
    storage: Storage,
    connection: Connection,
    prefs: Prefs,
) -> None:
    """Re-send media from the snapshot taken when the file first arrived.

    The Bot API has no reliable "view once" flag, and Telegram usually strips
    the media from ``reply_to_message`` for self-destructing files. The snapshot
    stored on arrival is therefore the trustworthy copy to resend.
    """
    original = message.reply_to_message
    if original is None:
        return
    is_owner_reply = bool(message.from_user and message.from_user.id == connection.owner_id)
    if not is_owner_reply:
        return
    if original.from_user and original.from_user.id == connection.owner_id:
        return  # the owner's own file: nothing to rescue

    if not prefs.capture_once:
        return

    snapshot = await storage.get_snapshot(
        connection.connection_id, message.chat.id, original.message_id
    )
    media_type = snapshot.media_type if snapshot else None
    file_id = snapshot.file_id if snapshot else None
    file_path = snapshot.file_path if snapshot else None

    # Some clients still include the media in the reply; use it as a fallback.
    if not (file_id or file_path):
        fallback = extract_media(original)
        if fallback is not None:
            media_type = fallback.kind
            file_id = fallback.file_id

    if not media_type or not (file_id or file_path):
        log.info(
            "view-once rescue skipped: no stored media for msg %s in chat %s (flag=%s)",
            original.message_id,
            message.chat.id,
            is_one_time(original),
        )
        return

    # A self-destructing file_id cannot be passed to send_photo, so prefer the
    # bytes cached at arrival whenever they are available.
    source = "cache" if file_path else "file_id"
    log.info(
        "view-once rescue: sending %s for msg %s via %s (file_id=%s)",
        media_type,
        original.message_id,
        source,
        (file_id or "")[:24],
    )

    card = once_card(original, prefs.language, media_type)
    caption = card if len(card) <= CAPTION_LIMIT else None
    sent = await send_media(
        bot,
        connection.owner_chat_id,
        kind=media_type,
        file_id=None if file_path else file_id,
        file_path=file_path,
        caption=caption,
    )
    if sent is None:
        await bot.send_message(
            connection.owner_chat_id,
            f"{card}\n\n{t(prefs.language, 'media_lost')}",
            parse_mode="HTML",
        )
    elif caption is None:
        await bot.send_message(connection.owner_chat_id, card, parse_mode="HTML")
