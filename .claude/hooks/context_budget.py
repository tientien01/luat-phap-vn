"""Warn when the session context grows past a budget (Stop, UserPromptSubmit).

Claude Code auto-compacts only near the 1M window, so a session can carry
300-500k tokens per turn (M2 session: 751 turns, median 302k). The context
size is read from the last assistant usage in the transcript.
"""

import json
import sys
from pathlib import Path

LIMIT = 400_000  # tokens; a fresh session starts near 40k (user: 200k too tight)
TAIL = 2_000_000  # bytes of transcript to scan from the end


def context_tokens(transcript: Path) -> int | None:
    """Input + cache tokens of the last assistant turn, or None."""
    with transcript.open("rb") as f:
        f.seek(max(0, transcript.stat().st_size - TAIL))
        lines = f.read().decode("utf-8", "replace").splitlines()
    for line in reversed(lines):
        try:
            usage = json.loads(line)["message"]["usage"]
        except (ValueError, KeyError, TypeError):
            continue
        return sum(
            usage.get(k, 0)
            for k in (
                "input_tokens",
                "cache_read_input_tokens",
                "cache_creation_input_tokens",
            )
        )
    return None


def main() -> int:
    event = json.load(sys.stdin)
    path = Path(event.get("transcript_path") or "")
    tokens = context_tokens(path) if path.is_file() else None
    if tokens is None or tokens < LIMIT:
        return 0
    k = tokens // 1000
    if event.get("hook_event_name") == "UserPromptSubmit":
        out = {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": (
                    f"Context budget: {k}k tokens > {LIMIT // 1000}k. Finish the "
                    "current step, update the active plan, and suggest /clear "
                    "or a new session at that milestone."
                ),
            }
        }
    else:
        out = {
            "systemMessage": (
                f"Context {k}k tokens > {LIMIT // 1000}k: mỗi lượt đọc lại "
                "toàn bộ. Nên /compact hoặc /clear ở mốc gần nhất của plan."
            )
        }
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
