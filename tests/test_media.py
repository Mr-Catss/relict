from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from aiogram import Bot
from aiogram.types import BufferedInputFile, Chat, Message, PhotoSize, Voice

from relict.media import delete_cached_files, extract_media, is_one_time, send_media

CHAT = Chat(id=100, type="private", first_name="Полина")
NOW = datetime.now(tz=timezone.utc)


def photo_message(**extra: object) -> Message:
    return Message(
        message_id=1,
        date=NOW,
        chat=CHAT,
        photo=[
            PhotoSize(file_id="small", file_unique_id="u-small", width=90, height=90),
            PhotoSize(
                file_id="big",
                file_unique_id="u-big",
                width=1280,
                height=1280,
                file_size=4096,
            ),
        ],
        **extra,  # type: ignore[arg-type]
    )


def test_extract_media_picks_the_largest_photo() -> None:
    media = extract_media(photo_message())
    assert media is not None
    assert media.kind == "photo"
    assert media.file_id == "big"
    assert media.file_size == 4096


def test_extract_media_handles_voice() -> None:
    message = Message(
        message_id=2,
        date=NOW,
        chat=CHAT,
        voice=Voice(file_id="v", file_unique_id="u-v", duration=3),
    )
    media = extract_media(message)
    assert media is not None
    assert media.kind == "voice"


def test_extract_media_returns_none_for_text() -> None:
    assert extract_media(Message(message_id=3, date=NOW, chat=CHAT, text="привет")) is None


def test_plain_media_is_not_one_time() -> None:
    assert is_one_time(photo_message()) is False


def test_one_time_flag_on_message_is_detected() -> None:
    assert is_one_time(photo_message(view_once=True)) is True


def test_one_time_flag_on_media_item_is_detected() -> None:
    message = Message(
        message_id=4,
        date=NOW,
        chat=CHAT,
        photo=[PhotoSize(file_id="x", file_unique_id="u-x", width=1, height=1, ttl_seconds=7)],
    )
    assert is_one_time(message) is True


def test_ttl_seconds_marks_one_time() -> None:
    assert is_one_time(photo_message(ttl_seconds=5)) is True


def test_zero_ttl_is_not_one_time() -> None:
    assert is_one_time(photo_message(ttl_seconds=0)) is False


class _FakeBot:
    """Minimal bot stub that rejects self-destructing file ids on send."""

    def __init__(self) -> None:
        self.calls: list[object] = []
        self.downloaded = False

    async def get_file(self, file_id: str) -> Any:
        return SimpleNamespace(file_path="photos/x.jpg")

    async def download_file(self, file_path: str) -> BytesIO:
        self.downloaded = True
        return BytesIO(b"fresh-photo")

    async def _send(self, chat_id: int, payload: object, **kwargs: object) -> str:
        self.calls.append(payload)
        if isinstance(payload, str):
            raise RuntimeError("can't use file of type SelfDestructingPhoto as Photo")
        return "sent"

    send_photo = _send
    send_video = _send
    send_animation = _send
    send_video_note = _send
    send_voice = _send
    send_audio = _send
    send_document = _send
    send_sticker = _send


async def test_send_media_falls_back_to_downloaded_bytes() -> None:
    bot = _FakeBot()
    result = await send_media(
        cast(Bot, bot),
        1,
        kind="photo",
        file_id="SelfDestructingPhoto-id",
        file_path=None,
    )
    assert result == "sent"
    assert bot.downloaded is True
    assert len(bot.calls) == 2
    assert isinstance(bot.calls[0], str)
    assert isinstance(bot.calls[1], BufferedInputFile)


async def test_delete_cached_files_only_counts_existing_files(tmp_path: Path) -> None:
    target = tmp_path / "cached.jpg"
    target.write_bytes(b"data")
    assert await delete_cached_files([str(target)]) == 1
    assert not target.exists()
    assert await delete_cached_files([str(target)]) == 0
