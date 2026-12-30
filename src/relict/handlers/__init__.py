"""Routers assembled into the dispatcher, in priority order."""

from __future__ import annotations

from aiogram import Router

from . import business, common, settings


def build_router() -> Router:
    router = Router(name="relict")
    # The settings router claims the ``?start=settings`` deep link first.
    router.include_router(settings.router)
    router.include_router(common.router)
    router.include_router(business.router)
    return router


__all__ = ["build_router"]
