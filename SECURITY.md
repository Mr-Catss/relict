# Security policy

## Reporting a vulnerability

Please open a private security advisory in the repository instead of a public issue. Do not
include real tokens or message contents in reports.

## What this bot stores

Running RELICT means running a local message archive. Anyone with access to the machine can
read the data, so treat the deployment like your own Telegram session.

| Data | Where | Lifetime |
|---|---|---|
| Text, entities and metadata of messages in connected chats | `DB_PATH` (SQLite, plain text) | `RETENTION_DAYS`, or until delivered as a deletion alert |
| Media references (`file_id`, `file_unique_id`) | `DB_PATH` | same |
| Media files, only when `CACHE_MEDIA=true` | `MEDIA_DIR` | same |
| Business connection ids, owner ids and notification preferences | `DB_PATH` | until the connection is removed |
| Bot token | `.env` (or environment) | until you revoke it in @BotFather |

Nothing is sent anywhere except to the account owner's private chat with the bot. A deletion
alert is delivered once and its snapshot is removed immediately. Disconnecting the bot and
running `/purge` delete both snapshots and their cached files; a cached file shared by another
snapshot is kept until nobody references it.

## Hardening checklist

- Keep `.env` out of version control — it is listed in `.gitignore`. On Linux/macOS run
  `chmod 600 .env`.
- Put `DB_PATH` and `MEDIA_DIR` on an encrypted volume; SQLite contents are not encrypted.
- Keep `CACHE_MEDIA=false` unless you need it: `file_id` references cost no disk space.
- Lower `RETENTION_DAYS` on shared machines.
- Restrict filesystem permissions of the account running the bot; in Docker the process runs as
  an unprivileged user.
- Revoke the token in @BotFather if the host is compromised — this kills every business
  connection immediately.

## Legal note

Recording other people's messages may require their consent where you live. You are responsible
for informing interlocutors and for using this software lawfully.
