# RELICT (Реликт)

<p align="center"><img src="assets/logo.png" alt="RELICT logo" width="220"></p>

**Nothing truly disappears.**

A Telegram Business bot that keeps what your chat partner takes back: deleted messages, edited
messages and view-once media.

**Русская версия: [README.ru.md](README.ru.md)**

## About

Telegram lets you attach a bot to your personal account through the **Chatbots** section of your
profile. Such a bot receives business updates, including `deleted_business_messages` and
`edited_business_message` — updates that are otherwise invisible on the platform.

RELICT runs on your own machine with long polling. It snapshots every message that passes
through the connection into a local SQLite database, and when a message disappears it sends you
a card with the original text and attachment in your private chat with the bot. Nothing is
uploaded to any third-party service.

> Telegram Premium is not required to connect a bot to a personal account.

## Features

- 🗑 **Deletion alerts** — text and attachment restored from a snapshot.
- ✏️ **Edit alerts** — a “Before → After” card in Telegram HTML with `<blockquote>`.
- 🔥 **View-once rescue** — reply to a self-destructing file *before* opening it.
- ⚙️ **Settings** — toggles for every alert type plus RU/EN language, opened with `/settings`
  or `t.me/<your_bot>?start=settings`. Switches update the existing message in place.
- 📊 **Status** — see exactly what is stored and how many cached files exist.
- 🧹 **Purge and retention** — `/purge` wipes snapshots and cached media; the janitor drops
  records older than `RETENTION_DAYS`.

## Requirements

- Python 3.10+ (or Docker)
- A bot token from [@BotFather](https://t.me/BotFather) with **Business Mode** enabled

## Installation

```bash
git clone <this-repository> relict
cd relict
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env    # Linux/macOS: cp .env.example .env
# Edit .env and replace BOT_TOKEN with your real token
python -m relict
```

With Docker:

```bash
copy .env.example .env
docker compose up -d
```

If `BOT_TOKEN` is empty, still a placeholder, or malformed, the bot exits with a readable message
instead of a traceback.

> Existing deployments: keep your original `.env`, `DB_PATH`, `MEDIA_DIR` and Docker volume configuration if you intend to reuse their data. This fresh repository does not migrate or replace any live deployment.

## Running without VSCode (Windows)

Three files in the project root do the job:

| File | Purpose |
|---|---|
| `start_bot.bat` | Normal run with a visible console |
| `start_bot_hidden.vbs` | Run minimized — no console flash, no focus steal |
| `stop_bot.bat` | Stop only this bot |

Once dependencies are installed and `.env` is filled in, a double click on `start_bot.bat` (or
`start_bot_hidden.vbs`) is enough — no editor or terminal needed.

`start_bot.bat` changes to its own folder, enables UTF-8, checks for `.venv` and `.env`, mirrors
output to `logs\bot.log`, and restarts the bot after 5 seconds on a crash. After five crashes within
a minute it stops to avoid a loop. A clean exit and Ctrl+C do not trigger a restart. The window
never closes silently — a keypress is required at the end.

Run `stop_bot.bat` to stop: it sets a stop flag and terminates only `python.exe` processes whose
command line contains this project's absolute `.venv` path plus `-m relict`. A bot started in some
other way cannot be identified reliably — close its window or end it in Task Manager. Other Python
programs are never touched.

## Setting up Business Mode

1. Open [@BotFather](https://t.me/BotFather), send `/mybots`, choose your bot.
2. Go to **Bot Settings → Business Mode → Turn on**.
3. Open your Telegram profile, tap **Edit**, find **Chatbots**.
4. Enter `@your_bot` and tap **Add**.
5. Keep the **read messages** permission enabled — without it no deletion or edit updates arrive.

The bot confirms the connection in your private chat. If the read permission is missing, it sends
an explicit warning. Removing the bot from Chatbots disconnects it and wipes the stored snapshots.

## Commands

| Command | What it does |
|---|---|
| `/start` | Connection instructions |
| `/settings` | Inline switches for alerts and language (also `?start=settings`) |
| `/status` | Active connections, snapshots, cached files, language and retention |
| `/purge` | Erase all snapshots of your account and their cached files |
| `/help` | Short help |

To rescue a view-once file, reply to it with any message **before** you open it. The bot sends the
file back as a normal attachment with a 🔥 card.

## Configuration

Settings come from environment variables in `.env` (see `.env.example`).

| Variable | Default | Purpose |
|---|---|---|
| `BOT_TOKEN` | — | Required. Token from @BotFather. |
| `PROXY_URL` | — | Optional HTTP proxy, e.g. `http://127.0.0.1:3067`. Empty = direct. |
| `DB_PATH` | `data/relict.db` | SQLite database for snapshots. |
| `MEDIA_DIR` | `data/media` | Cached media directory. |
| `CACHE_MEDIA` | `false` | Download media on arrival instead of relying on `file_id`. |
| `MAX_CACHE_FILE_MB` | `20` | Skip caching files larger than this (Bot API limit). |
| `RETENTION_DAYS` | `14` | Snapshot lifetime; `0` disables the janitor. |
| `CLEANUP_INTERVAL_MINUTES` | `60` | Janitor interval in minutes (minimum 1). |
| `LOG_LEVEL` | `INFO` | One of DEBUG, INFO, WARNING, ERROR, CRITICAL. |

With `CACHE_MEDIA=false` only Telegram `file_id` values are stored and the file is re-sent from
Telegram when needed. `CACHE_MEDIA=true` keeps a local copy, which survives `file_id` invalidation
but uses disk space.

> With `capture_once` enabled (the default), incoming media is also cached to disk when possible,
> even with `CACHE_MEDIA=false`. Self-destructing media is a special case: Telegram does **not**
> deliver it as a standalone `business_message`, so no early snapshot exists. It only appears inside
> the reply, with a `SelfDestructingPhoto` file id that `send_photo` refuses. When that happens the
> bot downloads the bytes with `getFile` and re-uploads them as a normal photo — so reply **before**
> opening the file.

**On Windows proxies.** aiogram does not read Windows/system proxy settings (WinINET). If
`api.telegram.org` is reachable only through a local proxy such as Karing, set `PROXY_URL` to that
proxy's HTTP address (for Karing, `http://127.0.0.1:3067`); otherwise the bot will try a direct
connection and fail even when the browser works.

## How it works

A deletion update contains only ids:

```json
{"business_connection_id": "...", "chat": {...}, "message_ids": [101, 102]}
```

So the content must be captured in advance:

```
business_message          → capture.py  → snapshots
edited_business_message   → old snapshot + new message → edit card
deleted_business_messages → pop snapshots by id        → deletion card
```

Modules: `handlers/{business,settings,common}.py` for updates, `capture.py` for snapshots,
`storage.py` for SQLite, `media.py` for extraction/rescue/re-send, `render.py` for HTML cards,
`i18n.py` for RU/EN strings, `janitor.py` for retention.

View-once detection is defensive: the Bot API has no stable documented flag, so `is_one_time()`
checks `view_once`, `is_one_time`, `one_time`, `self_destruct` and `ttl_seconds` in aiogram's
`model_extra` on the message, the media container and each media item. If no marker arrives, the
`capture_any_media` setting decides whether a replied-to file is saved.

## Privacy and consent

RELICT is a message archive: it stores text, metadata and `file_id` references (and optionally
whole files) on your disk. Only you, the account owner, receive the bot's messages. Recording
other people's messages may require their consent in your jurisdiction — inform your
interlocutors and use `/purge` when the data is no longer needed. See
[SECURITY.md](SECURITY.md) for retention details and host hardening.

## Development

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy
pytest
```

## Credits and license

Independent reimplementation inspired by the open-source
[vestige-bot](https://github.com/manch1915/vestige-bot) by manch1915, distributed under the MIT
License. The original author's copyright notice is retained in [LICENSE](LICENSE). This project
is also licensed under MIT.
