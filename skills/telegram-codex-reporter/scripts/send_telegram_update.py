#!/usr/bin/env python3
"""Send Codex run updates (plan/result/progress/error) to Telegram."""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from typing import List, Optional

MAX_TELEGRAM_TEXT = 4096
DEFAULT_CHUNK_SIZE = 3800


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send a structured Codex update message to Telegram."
    )
    parser.add_argument(
        "--event",
        required=True,
        choices=["plan", "progress", "result", "error"],
        help="Type of update to send.",
    )
    parser.add_argument(
        "--status",
        choices=["success", "partial", "failed"],
        default=None,
        help="Outcome status, generally used with --event result.",
    )
    parser.add_argument("--title", default=None, help="Short title for the update.")
    parser.add_argument("--message", default=None, help="Inline message body.")
    parser.add_argument(
        "--message-file",
        default=None,
        help="Path to file containing the message body.",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read message body from stdin.",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("TELEGRAM_BOT_TOKEN"),
        help="Telegram bot token (defaults to TELEGRAM_BOT_TOKEN).",
    )
    parser.add_argument(
        "--chat-id",
        default=os.environ.get("TELEGRAM_CHAT_ID"),
        help="Telegram chat ID (defaults to TELEGRAM_CHAT_ID).",
    )
    parser.add_argument(
        "--thread-id",
        type=int,
        default=_read_int_env("TELEGRAM_THREAD_ID"),
        help="Optional forum topic id (defaults to TELEGRAM_THREAD_ID).",
    )
    parser.add_argument(
        "--session-id",
        default=os.environ.get("CODEX_SESSION_ID"),
        help="Codex session id.",
    )
    parser.add_argument(
        "--thread-name",
        default=_first_nonempty_env("CODEX_THREAD_NAME", "CODEX_THREAD_TITLE"),
        help="Codex thread name (defaults to CODEX_THREAD_NAME/CODEX_THREAD_TITLE).",
    )
    parser.add_argument(
        "--run-id",
        default=os.environ.get("CODEX_RUN_ID"),
        help="Codex run id.",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("CODEX_MODEL"),
        help="Codex model identifier.",
    )
    parser.add_argument(
        "--cwd",
        default=os.getcwd(),
        help="Working directory associated with the run.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help=f"Max characters per Telegram message chunk (<= {MAX_TELEGRAM_TEXT}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="HTTP timeout in seconds for Telegram API requests.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print payload instead of sending it.",
    )
    args = parser.parse_args()

    if args.chunk_size < 200 or args.chunk_size > MAX_TELEGRAM_TEXT:
        parser.error(f"--chunk-size must be between 200 and {MAX_TELEGRAM_TEXT}")
    if sum(bool(value) for value in [args.message, args.message_file, args.stdin]) > 1:
        parser.error("Use only one of --message, --message-file, or --stdin.")
    if not args.dry_run:
        if not args.token:
            parser.error("Missing bot token. Set --token or TELEGRAM_BOT_TOKEN.")
        if not args.chat_id:
            parser.error("Missing chat id. Set --chat-id or TELEGRAM_CHAT_ID.")

    return args


def _read_int_env(name: str) -> Optional[int]:
    value = os.environ.get(name)
    if value is None or value == "":
        return None
    try:
        return int(value)
    except ValueError:
        raise SystemExit(f"Environment variable {name} must be an integer.")


def _first_nonempty_env(*names: str) -> Optional[str]:
    for name in names:
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()
    return None


def load_body(args: argparse.Namespace) -> str:
    if args.message is not None:
        return args.message.strip()
    if args.message_file is not None:
        with open(args.message_file, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    if args.stdin:
        return sys.stdin.read().strip()
    if not sys.stdin.isatty():
        return sys.stdin.read().strip()
    return ""


def build_message(args: argparse.Namespace, body: str) -> str:
    tags = {
        "plan": "CODEX PLAN",
        "progress": "CODEX PROGRESS",
        "result": "CODEX RESULT",
        "error": "CODEX ERROR",
    }

    lines = [f"[{tags[args.event]}]"]
    resolved_title = resolve_title(args)
    if resolved_title:
        lines.append(f"Title: {resolved_title}")
    if args.status:
        lines.append(f"Status: {args.status}")
    if args.session_id:
        lines.append(f"Session: {args.session_id}")
    if args.run_id:
        lines.append(f"Run: {args.run_id}")
    if args.model:
        lines.append(f"Model: {args.model}")
    if args.cwd:
        lines.append(f"CWD: {args.cwd}")
    lines.append("UTC: " + dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))

    if body:
        lines.extend(["", body])

    return "\n".join(lines).strip()


def resolve_title(args: argparse.Namespace) -> Optional[str]:
    if args.title:
        return args.title
    if args.thread_name:
        return args.thread_name
    if args.session_id:
        return args.session_id
    return None


def split_message(text: str, chunk_size: int) -> List[str]:
    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    remaining = text
    while len(remaining) > chunk_size:
        split_at = remaining.rfind("\n", 0, chunk_size)
        if split_at < chunk_size // 2:
            split_at = remaining.rfind(" ", 0, chunk_size)
        if split_at < chunk_size // 2:
            split_at = chunk_size
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()

    if remaining:
        chunks.append(remaining)
    return chunks


def send_chunk(
    token: str,
    chat_id: str,
    thread_id: Optional[int],
    text: str,
    timeout: float,
) -> dict:
    payload = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if thread_id is not None:
        payload["message_thread_id"] = thread_id

    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram API HTTP {exc.code}: {error_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Telegram API request failed: {exc.reason}") from exc


def main() -> int:
    args = parse_args()
    body = load_body(args)
    text = build_message(args, body)
    chunks = split_message(text, args.chunk_size)

    if args.dry_run:
        for index, chunk in enumerate(chunks, start=1):
            print(f"--- chunk {index}/{len(chunks)} ---")
            print(chunk)
        return 0

    for index, chunk in enumerate(chunks, start=1):
        result = send_chunk(
            token=args.token,
            chat_id=args.chat_id,
            thread_id=args.thread_id,
            text=chunk,
            timeout=args.timeout,
        )
        if not result.get("ok"):
            raise RuntimeError(f"Telegram API returned ok=false: {result}")
        print(f"Sent chunk {index}/{len(chunks)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
