"""tt-doctor passes on this repo and on a clean fixture, and fails on planted breaks."""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DOCTOR = REPO / ".claude/skills/tientien-mode/scripts/doctor.py"

PROFILE = """\
language: {chat: vi, files: en}
authority: [AGENTS.md]
done: make check
plans: plans
bricks: []
project_terms: [acme]
"""
SETTINGS = '{"hooks": {"Stop": [{"command": "python \\"$CLAUDE_PROJECT_DIR/h.py\\""}]}}'


def _run(root: Path, skill: Path | None = None) -> subprocess.CompletedProcess[str]:
    args = [sys.executable, str(DOCTOR), str(root)]
    if skill:
        args += ["--skill", str(skill)]
    return subprocess.run(
        args, check=False, capture_output=True, text=True, encoding="utf-8"
    )


def _fixture(tmp: Path) -> tuple[Path, Path]:
    skill = tmp / "skill"
    (skill / "core").mkdir(parents=True)
    (skill / "SKILL.md").write_text("Read `core/principles.md`.\n", encoding="utf-8")
    (skill / "core" / "principles.md").write_text("Log to `.tientien/state/f.md`.\n")
    (tmp / ".tientien" / "state").mkdir(parents=True)
    (tmp / ".tientien" / "state" / "f.md").write_text("", encoding="utf-8")
    (tmp / ".tientien" / "profile.yaml").write_text(PROFILE, encoding="utf-8")
    (tmp / "AGENTS.md").write_text("", encoding="utf-8")
    (tmp / "plans").mkdir()
    (tmp / ".claude").mkdir()
    (tmp / ".claude" / "settings.json").write_text(SETTINGS, encoding="utf-8")
    (tmp / "h.py").write_text("", encoding="utf-8")
    return tmp, skill


def test_repo_is_healthy() -> None:
    result = _run(REPO)
    assert result.returncode == 0, result.stdout


def test_clean_fixture_passes(tmp_path: Path) -> None:
    root, skill = _fixture(tmp_path)
    result = _run(root, skill)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("break_it", "message"),
    [
        (lambda r, s: (s / "SKILL.md").write_text("x\n" * 101), "101 lines"),
        (lambda r, s: (s / "core" / "principles.md").unlink(), "core/principles.md"),
        (lambda r, s: (r / ".tientien/state/f.md").unlink(), ".tientien/state/f.md"),
        (lambda r, s: (r / "AGENTS.md").unlink(), "path not found `AGENTS.md`"),
        (
            lambda r, s: (r / ".tientien/profile.yaml").write_text("plans: plans\n"),
            "missing `done`",
        ),
        (lambda r, s: (s / "worker.md").write_text("Run acme."), "term `acme`"),
        (lambda r, s: (r / "h.py").unlink(), "hook script not found `h.py`"),
    ],
)
def test_planted_break_fails(
    tmp_path: Path, break_it: Callable[[Path, Path], object], message: str
) -> None:
    root, skill = _fixture(tmp_path)
    break_it(root, skill)
    result = _run(root, skill)
    assert result.returncode == 1
    assert message in result.stdout
