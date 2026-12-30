"""Turning live business messages into snapshots we can resurrect later."""

from __future__ import annotations

import logging
import time

from aiogram import Bot
from aiogram.types import Message

from .config import Settings
from .media import cache_to_disk, extract_media
from .render import user_title
from .storage import Connection, Snapshot, Storage

log = logging.getLogger(__name__)


def build_snapshot(message: Message, connection: Connection) -> Snapshot:
    """Build an in-memory snapshot from an incoming business message."""
    media = extract_media(message)
    sender = message.from_user
    extra: dict[str, object] = {}
    if message.has_media_spoiler:
        extra["has_media_spoiler"] = True
    return Snapshot(
        connection_id=connection.connection_id,
        chat_id=message.chat.id,
        message_id=message.message_id,
        owner_id=connection.owner_id,
        sender_id=sender.id if sender else None,
        sender_name=user_title(sender),
        is_outgoing=bool(sender and sender.id == connection.owner_id),
        sent_at=int(message.date.timestamp()),
        saved_at=int(time.time()),
        text=message.text or message.caption,
        entities=[entity.model_dump(exclude_none=True) for entity in message.entities or []],
        media_type=media.kind if media else None,
        file_id=media.file_id if media else None,
        file_unique_id=media.file_unique_id if media else None,
        extra=extra,
    )


async def capture_message(
    bot: Bot,
    storage: Storage,
    settings: Settings,
    message: Message,
    connection: Connection,
    *,
    cache: bool | None = None,
) -> Snapshot:
    """Store a snapshot, optionally pulling the media onto local disk.

    ``cache`` overrides ``settings.cache_media``. The business handler enables it
    for incoming media when one-time rescue is on, because self-destructing
    files must be downloaded before the owner opens them.
    """
    snapshot = build_snapshot(message, connection)
    should_cache = settings.cache_media if cache is None else cache
    if should_cache and snapshot.file_id:
        media = extract_media(message)
        if media is not None:
            snapshot.file_path = await cache_to_disk(
                bot, media, settings.media_dir, settings.max_cache_file_bytes
            )
            if snapshot.file_path:
                log.debug("cached media %s at %s", media.file_unique_id, snapshot.file_path)
    await storage.put_snapshot(snapshot)
    log.debug("captured message %s/%s", message.chat.id, message.message_id)
    return snapshot
