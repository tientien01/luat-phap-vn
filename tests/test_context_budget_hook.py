"""The context-budget hook warns past 400k tokens and stays silent below."""

import json
import subprocess
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / ".claude/skills/tientien-mode/hooks"
HOOK = HOOKS / "scripts" / "context_budget.py"


def _run(event: dict[str, str]) -> str:
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(HOOK)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout


def _transcript(tmp: Path, cache_read: int) -> str:
    path = tmp / "t.jsonl"
    rows = [
        {"type": "user", "message": {"content": "hi"}},
        {"message": {"usage": {"input_tokens": 10, "cache_read_input_tokens": 1}}},
        {
            "message": {
                "usage": {"input_tokens": 10, "cache_read_input_tokens": cache_read}
            }
        },
        {"type": "user", "message": {"content": []}},
    ]
    path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    return str(path)


def test_warns_user_and_agent_past_budget(tmp_path: Path) -> None:
    # the M2 session peaked at 504k
    t = _transcript(tmp_path, 450_000)
    stop = json.loads(_run({"transcript_path": t, "hook_event_name": "Stop"}))
    assert stop["systemMessage"].startswith("Context 450k tokens > 400k")
    prompt = json.loads(
        _run({"transcript_path": t, "hook_event_name": "UserPromptSubmit"})
    )
    assert "450k" in prompt["hookSpecificOutput"]["additionalContext"]


def test_silent_below_budget_or_without_transcript(tmp_path: Path) -> None:
    t = _transcript(tmp_path, 40_000)
    assert _run({"transcript_path": t, "hook_event_name": "Stop"}) == ""
    assert _run({"hook_event_name": "Stop"}) == ""
