"""Finding, caching and re-sending media from business messages."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aiogram import Bot
from aiogram.types import BufferedInputFile, Message

log = logging.getLogger(__name__)

MEDIA_ATTRS = (
    "photo",
    "video",
    "animation",
    "video_note",
    "voice",
    "audio",
    "document",
    "sticker",
)

# The Bot API has no documented, stable view-once flag. aiogram keeps unknown
# fields in ``model_extra``, so several spellings are checked on every object.
ONE_TIME_FLAGS = ("view_once", "is_one_time", "one_time", "self_destruct", "ttl_seconds")


@dataclass(slots=True)
class MediaRef:
    kind: str
    file_id: str
    file_unique_id: str
    file_size: int | None = None
    file_name: str | None = None


def extract_media(message: Message) -> MediaRef | None:
    """Return a reference to the message's downloadable file, if there is one."""
    for attr in MEDIA_ATTRS:
        value = getattr(message, attr, None)
        if not value:
            continue
        item = max(value, key=lambda size: size.file_size or 0) if attr == "photo" else value
        return MediaRef(
            kind=attr,
            file_id=item.file_id,
            file_unique_id=item.file_unique_id,
            file_size=getattr(item, "file_size", None),
            file_name=getattr(item, "file_name", None),
        )
    return None


def _extra_flags(obj: Any) -> dict[str, Any]:
    extra = getattr(obj, "model_extra", None)
    return extra if isinstance(extra, dict) else {}


def _has_one_time_flag(obj: Any) -> bool:
    flags = _extra_flags(obj)
    for name in ONE_TIME_FLAGS:
        value = flags.get(name)
        if isinstance(value, bool) and value:
            return True
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return True
    return False


def is_one_time(message: Message) -> bool:
    """Best-effort detection of self-destructing media.

    Both the message and the concrete media object (including every photo size)
    are inspected. When Telegram sends no marker at all, ``False`` is returned
    and the user's ``capture_any_media`` preference decides what happens.
    """
    if _has_one_time_flag(message):
        return True
    media = extract_media(message)
    if media is None:
        return False
    container = getattr(message, media.kind, None)
    if isinstance(container, (list, tuple)):
        return any(_has_one_time_flag(item) for item in container)
    return _has_one_time_flag(container)


async def cache_to_disk(bot: Bot, media: MediaRef, media_dir: Path, max_bytes: int) -> str | None:
    """Download the file next to the snapshot so it outlives the original message."""
    if media.file_size is not None and media.file_size > max_bytes:
        log.info(
            "skip caching %s: %s bytes exceeds the limit", media.file_unique_id, media.file_size
        )
        return None
    try:
        file = await bot.get_file(media.file_id)
        if not file.file_path:
            return None
        suffix = Path(file.file_path).suffix
        if not re.fullmatch(r"\.[A-Za-z0-9]{1,10}", suffix):
            suffix = ".bin"
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", media.file_unique_id)[:80]
        target = media_dir / f"{safe_id}{suffix}"
        if not await asyncio.to_thread(target.exists):
            media_dir.mkdir(parents=True, exist_ok=True)
            await bot.download_file(file.file_path, destination=target)
        return str(target)
    except Exception as err:  # noqa: BLE001
        log.warning("failed to cache media %s: %s", media.file_unique_id, err)
        return None


def _unlink(path: Path) -> bool:
    try:
        path.unlink()
    except OSError:
        return False
    return True


async def delete_cached_files(paths: Iterable[str]) -> int:
    """Remove cached files from disk, returning how many were actually deleted."""
    removed = 0
    for raw in paths:
        if await asyncio.to_thread(_unlink, Path(raw)):
            removed += 1
    return removed


async def _download_bytes(bot: Bot, file_id: str) -> bytes | None:
    """Fetch the raw file bytes, bypassing file-id type restrictions on sending."""
    try:
        file = await bot.get_file(file_id)
        if not file.file_path:
            log.warning("get_file returned no path for %s", file_id[:24])
            return None
        stream = await bot.download_file(file.file_path)
        if stream is None:
            return None
        return stream.read()
    except Exception as err:  # noqa: BLE001
        log.warning("could not download %s: %s", file_id[:24], err)
        return None


async def send_media(
    bot: Bot,
    chat_id: int,
    *,
    kind: str,
    file_id: str | None,
    file_path: str | None,
    caption: str | None = None,
) -> Message | None:
    """Re-send saved media, preferring the original ``file_id`` over the cache."""
    senders: dict[str, Any] = {
        "photo": bot.send_photo,
        "video": bot.send_video,
        "animation": bot.send_animation,
        "video_note": bot.send_video_note,
        "voice": bot.send_voice,
        "audio": bot.send_audio,
        "document": bot.send_document,
        "sticker": bot.send_sticker,
    }
    sender = senders.get(kind, bot.send_document)
    supports_caption = kind not in {"video_note", "sticker"}
    kwargs: dict[str, Any] = {"caption": caption, "parse_mode": "HTML"} if supports_caption else {}

    if file_id:
        try:
            return await sender(chat_id, file_id, **kwargs)
        except Exception as err:  # noqa: BLE001
            log.warning("re-sending %s by file_id failed: %s", kind, err)
        # Self-destructing media has a file_id that cannot be passed to
        # send_photo, but its bytes can still be downloaded and re-uploaded.
        data = await _download_bytes(bot, file_id)
        if data:
            log.info("re-sending %s as fresh bytes (%s bytes)", kind, len(data))
            payload = BufferedInputFile(data, filename=f"{kind}.bin")
            try:
                return await sender(chat_id, payload, **kwargs)
            except Exception as err:  # noqa: BLE001
                log.warning("re-sending downloaded %s failed: %s", kind, err)

    if file_path:
        path = Path(file_path)
        if await asyncio.to_thread(path.exists):
            payload = BufferedInputFile(
                await asyncio.to_thread(path.read_bytes), filename=path.name
            )
            try:
                return await sender(chat_id, payload, **kwargs)
            except Exception as err:  # noqa: BLE001
                log.warning("re-sending cached %s failed: %s", kind, err)
    return None
