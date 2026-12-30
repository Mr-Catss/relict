"""Private-chat commands: ``/start``, ``/help``, ``/status`` and ``/purge``."""

from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from ..config import Settings
from ..i18n import t
from ..janitor import cleanup_orphaned_files
from ..storage import Storage

router = Router(name="common")
router.message.filter(F.chat.type == "private")


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, storage: Storage) -> None:
    # The ``?start=settings`` deep link is claimed by the settings router.
    prefs = await storage.get_prefs(message.chat.id)
    me = await bot.me()
    username = f"@{me.username}" if me.username else me.full_name
    await message.answer(t(prefs.language, "start", bot_username=username))


@router.message(Command("help"))
async def cmd_help(message: Message, storage: Storage) -> None:
    prefs = await storage.get_prefs(message.chat.id)
    await message.answer(t(prefs.language, "help"))


@router.message(Command("status"))
async def cmd_status(message: Message, storage: Storage, settings: Settings) -> None:
    prefs = await storage.get_prefs(message.chat.id)
    stats = await storage.stats(message.chat.id)
    text = t(
        prefs.language,
        "status",
        connections=stats["connections"],
        snapshots=stats["snapshots"],
        media_files=stats["media_files"],
        lang_name=t(prefs.language, "language_name"),
        retention=settings.retention_days,
    )
    if not stats["connections"]:
        text += "\n\n" + t(prefs.language, "status_not_connected")
    await message.answer(text)


@router.message(Command("purge"))
async def cmd_purge(message: Message, storage: Storage) -> None:
    prefs = await storage.get_prefs(message.chat.id)
    result = await storage.forget_owner(message.chat.id)
    files = await cleanup_orphaned_files(storage, result.files)
    await message.answer(t(prefs.language, "purged", count=result.snapshots, files=files))
