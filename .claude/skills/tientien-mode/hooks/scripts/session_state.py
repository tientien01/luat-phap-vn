"""SessionStart hook: inject tientien-mode state into the new session.

Lists active plans (open steps, questions parked for the user) and the size
of the friction log. It is an index only: the agent still reads the plan
for the task before resuming. Stdlib only.
"""

import json
import os
import re
import sys
from pathlib import Path

DATED_LINE = re.compile(r"^- \d{4}-\d{2}-\d{2}", re.MULTILINE)


def plans_dir(root: Path) -> Path:
    profile = root / ".tientien" / "profile.yaml"
    if profile.is_file():
        # shortcut: regex, not YAML, to stay stdlib-only; use yaml if `plans` nests
        found = re.search(
            r"^plans:\s*[\"']?([^\s#\"']+)",
            profile.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        if found:
            return root / found.group(1)
    return root / "docs" / "plans" / "active"


MODES = ("solo", "team")


def mode(root: Path) -> str:
    """State file (personal, gitignored), then profile `mode`, then solo."""
    state = root / ".tientien" / "state" / "mode"
    if state.is_file() and (value := state.read_text("utf-8").strip()) in MODES:
        return value
    profile = root / ".tientien" / "profile.yaml"
    if profile.is_file():
        text = profile.read_text("utf-8")
        found = re.search(r"^mode:\s*(\w+)", text, re.MULTILINE)
        if found and found.group(1) in MODES:
            return found.group(1)
    return "solo"


def section(text: str, name: str) -> str:
    """Body of the `## name` section, or '' if absent."""
    found = re.search(
        rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    return found.group(1) if found else ""


def summary(root: Path) -> str | None:
    lines = [f"- mode: {mode(root)}"] if (root / ".tientien").is_dir() else []
    folder = plans_dir(root)
    for plan in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        if plan.name.lower() == "readme.md":
            continue
        text = plan.read_text(encoding="utf-8")
        title = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")),
            plan.stem,
        )
        steps = section(text, "Progress").count("- [ ]")
        asks = section(text, "Needs your input").count("- [ ]")
        rel = plan.relative_to(root).as_posix()
        lines.append(f"- {rel}: {title} ({steps} open steps, {asks} parked)")
    friction = root / ".tientien" / "state" / "friction.md"
    if friction.is_file():
        count = len(DATED_LINE.findall(friction.read_text(encoding="utf-8")))
        lines.append(f"- .tientien/state/friction.md: {count} entries")
    if not lines:
        return None
    return "tientien-mode state at session start:\n" + "\n".join(lines)


def main() -> int:
    event = json.load(sys.stdin)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
    text = summary(root)
    if text:
        out = {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": text,
            }
        }
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
