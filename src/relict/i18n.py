"""All user-facing strings, in Russian and English.

Nothing in the handlers should contain a literal reply text: add a key here and
look it up with :func:`t` instead.
"""

from __future__ import annotations

from typing import Any

DEFAULT_LANGUAGE = "ru"

RU: dict[str, str] = {
    "language_name": "Русский",
    "cmd_start_desc": "Как подключить бота",
    "cmd_settings_desc": "Настройки уведомлений",
    "cmd_status_desc": "Что хранится",
    "cmd_purge_desc": "Стереть все данные",
    "cmd_help_desc": "Справка",
    "start": (
        "<b>RELICT</b> — хранитель следов.\n\n"
        "Я подключаюсь к вашему аккаунту как чат-бот и сохраняю то, что исчезает:\n"
        "• 🗑 <b>удалённые сообщения</b> — пришлю копию сразу после удаления;\n"
        "• ✏️ <b>изменённые сообщения</b> — покажу, что было и что стало;\n"
        "• 🔥 <b>одноразовые медиа</b> — ответьте на файл до просмотра, и он останется у вас.\n\n"
        "<b>Как подключить (Telegram Premium не нужен):</b>\n"
        "1. Откройте профиль и нажмите «Изм.»\n"
        "2. Найдите раздел «Автоматизация чатов»\n"
        "3. Введите {bot_username} и нажмите «Добавить»\n"
        "4. Оставьте разрешение «читать сообщения» включённым\n\n"
        "Затем откройте /settings — там включается и отключается каждое уведомление."
    ),
    "help": (
        "<b>Команды</b>\n"
        "/start — как подключить бота\n"
        "/settings — переключатели уведомлений\n"
        "/status — что именно хранится\n"
        "/purge — стереть снимки и кэш медиа\n"
        "/help — эта справка\n\n"
        "<b>Одноразовые медиа.</b> До просмотра ответьте на одноразовый файл любым "
        "сообщением — я сохраню его вам."
    ),
    "settings_title": "⚙️ <b>Настройки</b>\n\nНажмите на пункт, чтобы включить или отключить его.",
    "settings_saved": "Сохранено",
    "pref_notify_deleted": "🗑 Уведомления об удалении",
    "pref_notify_edited": "✏️ Уведомления об изменении",
    "pref_capture_once": "🔥 Сохранение одноразок",
    "pref_include_own": "👤 Учитывать мои сообщения",
    "pref_capture_any_media": "📎 Сохранять любое медиа в ответе",
    "pref_on": "вкл",
    "pref_off": "выкл",
    "btn_language": "🌐 Язык: Русский",
    "connected": (
        "✅ Бот подключён к вашему аккаунту.\n\n"
        "Теперь я слежу за удалёнными и изменёнными сообщениями. Настройки: /settings"
    ),
    "disconnected": "👋 Бот отключён от аккаунта. Сохранённые снимки и файлы удалены.",
    "no_read_right": (
        "⚠️ У бота нет права <b>читать сообщения</b>, поэтому уведомления не заработают.\n"
        "Профиль → «Изм.» → «Автоматизация чатов» → разрешите боту читать сообщения."
    ),
    "deleted_header": "🗑 <b>Удалённое сообщение</b>",
    "edited_header": "✏️ <b>Изменённое сообщение</b>",
    "once_header": "🔥 <b>Одноразовое сообщение сохранено</b>",
    "old_version": "<b>Было:</b>",
    "new_version": "<b>Стало:</b>",
    "from_label": "От",
    "chat_label": "Чат",
    "time_label": "Время",
    "attachment_label": "Вложение",
    "no_content": "<i>Содержимое не сохранилось — сообщение пришло до подключения бота.</i>",
    "media_lost": "<i>Файл больше недоступен: Telegram отозвал ссылку на него.</i>",
    "status": (
        "<b>Хранилище</b>\n"
        "Активных подключений: {connections}\n"
        "Снимков сообщений: {snapshots}\n"
        "Файлов в кэше: {media_files}\n"
        "Язык: {lang_name}\n"
        "Срок хранения: {retention} дн.\n\n"
        "Настройки: /settings"
    ),
    "status_not_connected": "⚠️ Бот ещё не подключён к аккаунту. Как это сделать — /start",
    "purged": "🧹 Удалено снимков: {count}, файлов из кэша: {files}.",
    "media_photo": "🖼 фото",
    "media_video": "🎬 видео",
    "media_animation": "🎞 GIF",
    "media_video_note": "⭕️ видеосообщение",
    "media_voice": "🎤 голосовое",
    "media_audio": "🎵 аудио",
    "media_document": "📄 файл",
    "media_sticker": "🩹 стикер",
    "config_error": "Ошибка конфигурации: {details}",
    "config_token_missing": (
        "BOT_TOKEN не задан. Скопируйте .env.example в .env и впишите токен от @BotFather."
    ),
    "config_token_placeholder": (
        "BOT_TOKEN содержит пример из .env.example. Замените его на настоящий токен."
    ),
    "config_token_invalid": "BOT_TOKEN выглядит некорректно (ожидается формат <id>:<ключ>).",
    "config_proxy_invalid": (
        "PROXY_URL должен быть HTTP-прокси вида http://host:port (например, http://127.0.0.1:3067)."
    ),
    "config_positive": "{name} должен быть положительным числом.",
    "config_retention": "RETENTION_DAYS должен быть 0 или больше.",
    "config_interval": "CLEANUP_INTERVAL_MINUTES должен быть не меньше 1.",
    "config_log_level": "LOG_LEVEL должен быть одним из DEBUG, INFO, WARNING, ERROR, CRITICAL.",
    "startup_interrupted": "Бот остановлен.",
    "startup_api_error": (
        "Не удалось запустить бота: {error}. Проверьте токен и соединение с Telegram."
    ),
}

EN: dict[str, str] = {
    "language_name": "English",
    "cmd_start_desc": "How to connect",
    "cmd_settings_desc": "Notification settings",
    "cmd_status_desc": "What is stored",
    "cmd_purge_desc": "Erase all data",
    "cmd_help_desc": "Help",
    "start": (
        "<b>RELICT</b> — the keeper of traces.\n\n"
        "I attach to your account as a chatbot and save what disappears:\n"
        "• 🗑 <b>deleted messages</b> — a copy arrives the moment they are gone;\n"
        "• ✏️ <b>edited messages</b> — you see the before and the after;\n"
        "• 🔥 <b>view-once media</b> — reply to the file before opening it, "
        "and it stays with you.\n\n"
        "<b>How to connect (no Telegram Premium needed):</b>\n"
        "1. Open your profile and tap “Edit”\n"
        "2. Find the “Chatbots” section\n"
        "3. Enter {bot_username} and tap “Add”\n"
        "4. Keep the “read messages” permission enabled\n\n"
        "Then open /settings to turn each notification on or off."
    ),
    "help": (
        "<b>Commands</b>\n"
        "/start — how to connect the bot\n"
        "/settings — notification switches\n"
        "/status — what is actually stored\n"
        "/purge — wipe snapshots and cached media\n"
        "/help — this message\n\n"
        "<b>View-once media.</b> Reply to a view-once file with any message before "
        "opening it and I will save it for you."
    ),
    "settings_title": "⚙️ <b>Settings</b>\n\nTap an item to turn it on or off.",
    "settings_saved": "Saved",
    "pref_notify_deleted": "🗑 Deletion alerts",
    "pref_notify_edited": "✏️ Edit alerts",
    "pref_capture_once": "🔥 Save view-once media",
    "pref_include_own": "👤 Include my own messages",
    "pref_capture_any_media": "📎 Save any replied-to media",
    "pref_on": "on",
    "pref_off": "off",
    "btn_language": "🌐 Language: English",
    "connected": (
        "✅ The bot is connected to your account.\n\n"
        "I am watching for deleted and edited messages now. Settings: /settings"
    ),
    "disconnected": "👋 The bot was disconnected. Stored snapshots and files have been removed.",
    "no_read_right": (
        "⚠️ The bot has no <b>read messages</b> right, so alerts will not work.\n"
        "Profile → “Edit” → “Chatbots” → allow the bot to read messages."
    ),
    "deleted_header": "🗑 <b>Deleted message</b>",
    "edited_header": "✏️ <b>Edited message</b>",
    "once_header": "🔥 <b>View-once message saved</b>",
    "old_version": "<b>Before:</b>",
    "new_version": "<b>After:</b>",
    "from_label": "From",
    "chat_label": "Chat",
    "time_label": "Time",
    "attachment_label": "Attachment",
    "no_content": "<i>Nothing was stored — the message predates the connection.</i>",
    "media_lost": "<i>The file is gone: Telegram revoked its reference.</i>",
    "status": (
        "<b>Storage</b>\n"
        "Active connections: {connections}\n"
        "Stored snapshots: {snapshots}\n"
        "Cached files: {media_files}\n"
        "Language: {lang_name}\n"
        "Retention: {retention} days\n\n"
        "Settings: /settings"
    ),
    "status_not_connected": "⚠️ The bot is not connected yet. See /start for instructions.",
    "purged": "🧹 Snapshots removed: {count}, cached files: {files}.",
    "media_photo": "🖼 photo",
    "media_video": "🎬 video",
    "media_animation": "🎞 GIF",
    "media_video_note": "⭕️ video message",
    "media_voice": "🎤 voice message",
    "media_audio": "🎵 audio",
    "media_document": "📄 file",
    "media_sticker": "🩹 sticker",
    "config_error": "Configuration error: {details}",
    "config_token_missing": (
        "BOT_TOKEN is not set. Copy .env.example to .env and put the @BotFather token there."
    ),
    "config_token_placeholder": (
        "BOT_TOKEN still contains the .env.example placeholder. Replace it with a real token."
    ),
    "config_token_invalid": "BOT_TOKEN looks invalid (expected format <id>:<key>).",
    "config_proxy_invalid": (
        "PROXY_URL must be an HTTP proxy like http://host:port (for example http://127.0.0.1:3067)."
    ),
    "config_positive": "{name} must be a positive number.",
    "config_retention": "RETENTION_DAYS must be 0 or greater.",
    "config_interval": "CLEANUP_INTERVAL_MINUTES must be at least 1.",
    "config_log_level": "LOG_LEVEL must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL.",
    "startup_interrupted": "Bot stopped.",
    "startup_api_error": (
        "Could not start the bot: {error}. Check the token and the Telegram connection."
    ),
}

LANGUAGES: dict[str, dict[str, str]] = {"ru": RU, "en": EN}


def t(language: str, key: str, **kwargs: Any) -> str:
    """Translate ``key`` into ``language``, falling back to Russian."""
    template = LANGUAGES.get(language, RU).get(key) or RU.get(key) or key
    return template.format(**kwargs) if kwargs else template


def has_text(language: str, key: str) -> bool:
    """Return whether a locale (or the Russian fallback) defines ``key``."""
    return key in LANGUAGES.get(language, RU) or key in RU


def next_language(language: str) -> str:
    """Cycle through the supported languages."""
    order = list(LANGUAGES)
    if language not in order:
        return DEFAULT_LANGUAGE
    return order[(order.index(language) + 1) % len(order)]
