from __future__ import annotations

import time

import pytest

from relict.storage import Connection, Snapshot, Storage


def make_snapshot(message_id: int = 1, **overrides: object) -> Snapshot:
    payload: dict[str, object] = {
        "connection_id": "conn-1",
        "chat_id": 100,
        "message_id": message_id,
        "owner_id": 42,
        "sent_at": int(time.time()),
        "sender_name": "Полина",
        "text": "любое сообщение",
    }
    payload.update(overrides)
    return Snapshot(**payload)  # type: ignore[arg-type]


async def test_connection_roundtrip(storage: Storage, connection: Connection) -> None:
    await storage.save_connection(connection)
    stored = await storage.get_connection("conn-1")
    assert stored is not None
    assert stored.owner_id == 42
    assert stored.can_read is True

    await storage.disable_connection("conn-1")
    stored = await storage.get_connection("conn-1")
    assert stored is not None and stored.is_enabled is False


async def test_prefs_default_and_toggle(storage: Storage) -> None:
    prefs = await storage.get_prefs(42)
    assert prefs.notify_deleted is True
    assert prefs.include_own is False
    assert prefs.language == "ru"

    prefs = await storage.toggle_pref(42, "notify_deleted")
    assert prefs.notify_deleted is False
    prefs = await storage.toggle_pref(42, "notify_deleted")
    assert prefs.notify_deleted is True

    prefs = await storage.set_language(42, "en")
    assert prefs.language == "en"


async def test_toggle_unknown_pref_is_rejected(storage: Storage) -> None:
    with pytest.raises(ValueError, match="unknown preference"):
        await storage.toggle_pref(42, "drop table")


async def test_snapshot_upsert_keeps_cached_file(storage: Storage) -> None:
    await storage.put_snapshot(make_snapshot(file_path="/tmp/a.jpg", media_type="photo"))
    await storage.put_snapshot(make_snapshot(text="изменено", media_type="photo"))

    stored = await storage.get_snapshot("conn-1", 100, 1)
    assert stored is not None
    assert stored.text == "изменено"
    assert stored.file_path == "/tmp/a.jpg"


async def test_pop_snapshots_returns_and_forgets(storage: Storage) -> None:
    await storage.put_snapshot(make_snapshot(1))
    await storage.put_snapshot(make_snapshot(2))

    popped = await storage.pop_snapshots("conn-1", 100, [1, 2, 3])
    assert [item.message_id for item in popped] == [1, 2]
    assert await storage.pop_snapshots("conn-1", 100, [1, 2]) == []
    assert await storage.pop_snapshots("conn-1", 100, []) == []


async def test_purge_older_than_returns_cached_paths(storage: Storage) -> None:
    old = make_snapshot(1, file_path="/tmp/old.jpg")
    old.saved_at = int(time.time()) - 10_000
    await storage.put_snapshot(old)
    await storage.put_snapshot(make_snapshot(2))

    paths = await storage.purge_older_than(5_000)
    assert paths == ["/tmp/old.jpg"]
    assert await storage.get_snapshot("conn-1", 100, 1) is None
    assert await storage.get_snapshot("conn-1", 100, 2) is not None


async def test_forget_owner_reports_files_and_stats(
    storage: Storage, connection: Connection
) -> None:
    await storage.save_connection(connection)
    await storage.put_snapshot(make_snapshot(1, file_path="/tmp/shared.jpg"))
    await storage.put_snapshot(make_snapshot(2))

    assert await storage.stats(42) == {"snapshots": 2, "media_files": 1, "connections": 1}
    assert await storage.is_media_referenced("/tmp/shared.jpg") is True

    result = await storage.forget_owner(42)
    assert result.snapshots == 2
    assert result.files == ["/tmp/shared.jpg"]
    assert await storage.is_media_referenced("/tmp/shared.jpg") is False
    assert await storage.stats(42) == {"snapshots": 0, "media_files": 0, "connections": 1}


async def test_owner_media_paths_are_distinct(storage: Storage) -> None:
    await storage.put_snapshot(make_snapshot(1, file_path="/tmp/one.jpg"))
    await storage.put_snapshot(make_snapshot(2, file_path="/tmp/one.jpg"))
    assert await storage.owner_media_paths(42) == ["/tmp/one.jpg"]
