---
name: telegram-codex-reporter
description: Send Codex session and execution updates to Telegram chats. Use when a user asks Codex to push run metadata, plans, progress, final results, or blocker/error summaries to Telegram during task execution.
---

# Telegram Codex Reporter

Send structured run updates to Telegram by using `scripts/send_telegram_update.py`.

## Quick Setup

1. Set credentials in environment variables:
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
2. Optionally set:
`TELEGRAM_THREAD_ID` (forum topic), `CODEX_SESSION_ID`, `CODEX_RUN_ID`, `CODEX_MODEL`
3. Use the bundled script for all sends:

```bash
python3 scripts/send_telegram_update.py --event plan --title "Run started" --message "..."
```

## Workflow

1. Send a `plan` message before substantial execution.
2. Send `progress` only for long-running tasks or major state changes.
3. Send a `result` message at completion with:
   - outcome (`success`, `partial`, or `failed`)
   - key outputs (files, commands, links)
   - next actions if needed
4. Send `error` immediately when blocked by missing credentials, permissions, or external failures.

## Message Rules

1. Keep messages concise and factual.
2. Include run identity fields (`session_id`, `run_id`) when available.
3. Prefer plain text to avoid markdown escaping issues.
4. Do not include secrets in message content.
5. Use `--message-file` for long outputs instead of forcing inline text.
6. Let title auto-resolve: `thread name` first, fallback to `session id` (`--title` only for manual override).

## Commands

Plan notification:

```bash
python3 scripts/send_telegram_update.py \
  --event plan \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --run-id "$CODEX_RUN_ID" \
  --message $'1) Inspect codebase\n2) Patch files\n3) Run tests'
```

Final result notification:

```bash
python3 scripts/send_telegram_update.py \
  --event result \
  --status success \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --run-id "$CODEX_RUN_ID" \
  --message-file /tmp/codex-result.txt
```

Dry-run test:

```bash
python3 scripts/send_telegram_update.py \
  --event plan \
  --title "Dry Run" \
  --message "Connectivity check" \
  --dry-run
```

## Reference

Read `references/telegram-reporting.md` for full argument details and templates.
