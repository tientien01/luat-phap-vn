"""The session-state hook summarizes active plans and friction, silent when none."""

import json
import os
import subprocess
import sys
from pathlib import Path

HOOK = (
    Path(__file__).resolve().parents[1]
    / ".claude/skills/tientien-mode/hooks/scripts/session_state.py"
)

PLAN = """# Execution Plan: Demo

## Progress

- [x] 1. Done.
- [ ] 2. Open.
- [ ] 3. Open.

## Needs your input

- [ ] 2026-12-01 — Which source? Recommend (a).

## Validation
"""


def _run(root: Path) -> str:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(HOOK)],
        input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(root)}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=True,
    ).stdout


def test_summarizes_plans_and_friction(tmp_path: Path) -> None:
    (tmp_path / ".tientien" / "state").mkdir(parents=True)
    (tmp_path / ".tientien" / "profile.yaml").write_text(
        "plans: work/plans # comment\n", encoding="utf-8"
    )
    (tmp_path / ".tientien" / "state" / "friction.md").write_text(
        "# Friction log\n\nFormat: `- YYYY-MM-DD | ...`\n\n"
        "- 2026-12-01 | a | b | c\n- 2026-12-02 | a | b | c\n",
        encoding="utf-8",
    )
    plans = tmp_path / "work" / "plans"
    plans.mkdir(parents=True)
    (plans / "README.md").write_text("# Index\n- [ ] not a plan\n", encoding="utf-8")
    (plans / "demo.md").write_text(PLAN, encoding="utf-8")

    context = json.loads(_run(tmp_path))["hookSpecificOutput"]["additionalContext"]

    assert "work/plans/demo.md: Execution Plan: Demo (2 open steps, 1 parked)" in (
        context
    )
    assert "README" not in context
    assert "friction.md: 2 entries" in context


def test_quoted_plans_path(tmp_path: Path) -> None:
    (tmp_path / ".tientien").mkdir()
    (tmp_path / ".tientien" / "profile.yaml").write_text(
        'plans: "work/plans"\n', encoding="utf-8"
    )
    (tmp_path / "work" / "plans").mkdir(parents=True)
    (tmp_path / "work" / "plans" / "demo.md").write_text(PLAN, encoding="utf-8")

    assert "work/plans/demo.md" in _run(tmp_path)


def test_silent_without_state(tmp_path: Path) -> None:
    assert _run(tmp_path) == ""


def _context(root: Path) -> str:
    return str(json.loads(_run(root))["hookSpecificOutput"]["additionalContext"])


def test_mode_defaults_to_solo(tmp_path: Path) -> None:
    (tmp_path / ".tientien").mkdir()
    (tmp_path / ".tientien" / "profile.yaml").write_text("plans: p\n", "utf-8")

    assert "- mode: solo" in _context(tmp_path)


def test_mode_file_overrides_profile(tmp_path: Path) -> None:
    (tmp_path / ".tientien" / "state").mkdir(parents=True)
    (tmp_path / ".tientien" / "profile.yaml").write_text("mode: solo\n", "utf-8")
    (tmp_path / ".tientien" / "state" / "mode").write_text("team\n", "utf-8")

    assert "- mode: team" in _context(tmp_path)


def test_unknown_mode_falls_back_to_profile(tmp_path: Path) -> None:
    (tmp_path / ".tientien" / "state").mkdir(parents=True)
    (tmp_path / ".tientien" / "profile.yaml").write_text(
        "mode: team # default\n", "utf-8"
    )
    (tmp_path / ".tientien" / "state" / "mode").write_text("turbo\n", "utf-8")

    assert "- mode: team" in _context(tmp_path)
