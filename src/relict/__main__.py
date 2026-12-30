"""Entry point: wire the bot, dispatcher and janitor together."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand

from .config import ConfigError, Settings, load_settings
from .handlers import build_router
from .i18n import t
from .janitor import run_janitor
from .middlewares import DependenciesMiddleware
from .storage import Storage

log = logging.getLogger("relict")

COMMAND_KEYS = ("start", "settings", "status", "purge", "help")


def build_commands(language: str) -> list[BotCommand]:
    """Build the bot command menu for one UI language."""
    return [
        BotCommand(
            command=key,
            description=t(language, f"cmd_{key}_desc"),
            language_code=language,
        )
        for key in COMMAND_KEYS
    ]


COMMANDS = build_commands("ru") + build_commands("en")


def build_dispatcher(storage: Storage, settings: Settings) -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.update.outer_middleware(DependenciesMiddleware(storage, settings))
    dispatcher.include_router(build_router())
    return dispatcher


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )

    storage = Storage(settings.db_path)
    await storage.connect()

    # aiogram does not read Windows/system proxy settings, so an explicit
    # proxy is required when api.telegram.org is only reachable that way.
    session = AiohttpSession(proxy=settings.proxy_url) if settings.proxy_url else None
    bot = Bot(
        token=settings.bot_token.get_secret_value(),
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = build_dispatcher(storage, settings)
    janitor = asyncio.create_task(run_janitor(storage, settings))

    try:
        await bot.set_my_commands(COMMANDS)
        me = await bot.me()
        log.info("starting as @%s", me.username)
        await dispatcher.start_polling(
            bot,
            allowed_updates=dispatcher.resolve_used_update_types(),
        )
    finally:
        janitor.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await janitor
        await storage.close()
        await bot.session.close()


def run() -> None:
    """Console entry point with friendly errors instead of tracebacks."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(t("ru", "startup_interrupted"), file=sys.stderr)
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from None
    except TelegramAPIError as exc:
        print(t("ru", "startup_api_error", error=exc), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    run()
