# Telegram Reporting Reference

## Environment Variables

- `TELEGRAM_BOT_TOKEN`: Bot token from BotFather
- `TELEGRAM_CHAT_ID`: Target chat ID
- `TELEGRAM_THREAD_ID` (optional): Topic id for forum-enabled group chats
- `CODEX_SESSION_ID` (optional): Session identifier
- `CODEX_THREAD_NAME` (optional): Thread name used as default title
- `CODEX_THREAD_TITLE` (optional): Alternate env var for thread title
- `CODEX_RUN_ID` (optional): Run identifier
- `CODEX_MODEL` (optional): Model name

## Command Templates

Plan update:

```bash
python3 scripts/send_telegram_update.py \
  --event plan \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --run-id "$CODEX_RUN_ID" \
  --message $'1) Inspect\n2) Implement\n3) Verify'
```

Progress update:

```bash
python3 scripts/send_telegram_update.py \
  --event progress \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --message "Patch applied; running tests."
```

Result update:

```bash
python3 scripts/send_telegram_update.py \
  --event result \
  --status success \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --message-file /tmp/codex-result.txt
```

Blocked/error update:

```bash
python3 scripts/send_telegram_update.py \
  --event error \
  --status failed \
  --thread-name "$CODEX_THREAD_NAME" \
  --session-id "$CODEX_SESSION_ID" \
  --message "Missing TELEGRAM_BOT_TOKEN in environment."
```

Dry-run validation:

```bash
python3 scripts/send_telegram_update.py \
  --event plan \
  --title "Dry Run" \
  --message "Connectivity check" \
  --dry-run
```

## Notes

- Keep each message concise and outcome-focused.
- Title resolution order: `--title` override, then `thread name`, then `session id`.
- Use `--message-file` for long content; the script auto-splits oversized messages.
- Use plain text only; markdown formatting is intentionally avoided for reliability.
