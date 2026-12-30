"""Periodic retention sweeps and shared cached-file cleanup."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable

from .config import Settings
from .media import delete_cached_files
from .storage import Storage

log = logging.getLogger(__name__)


async def cleanup_orphaned_files(storage: Storage, paths: Iterable[str]) -> int:
    """Delete cached files no snapshot references any more."""
    safe_paths = [path for path in paths if not await storage.is_media_referenced(path)]
    return await delete_cached_files(safe_paths)


async def _sweep(storage: Storage, settings: Settings) -> tuple[int, int]:
    paths = await storage.purge_older_than(settings.retention_days * 86400)
    removed_files = await cleanup_orphaned_files(storage, paths)
    return len(paths), removed_files


async def run_janitor(storage: Storage, settings: Settings) -> None:
    """Drop snapshots older than the retention window, forever."""
    if settings.retention_days <= 0:
        log.info("retention disabled, janitor is not running")
        return

    interval = settings.cleanup_interval_minutes * 60
    while True:
        try:
            snapshots, files = await _sweep(storage, settings)
            if snapshots or files:
                log.info("janitor removed %s snapshots and %s cached files", snapshots, files)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("janitor sweep failed")
        await asyncio.sleep(interval)
