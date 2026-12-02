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
workflow: AGENTS.md
templates: {plan: AGENTS.md}
bricks: []
project_terms: [acme]
"""
SETTINGS = (
    '{"hooks": {"Stop": [{"hooks": [{"type": "command",'
    ' "command": "python \\"$CLAUDE_PROJECT_DIR/h.py\\""}]}]}}'
)


def _run(root: Path, skill: Path | None = None) -> subprocess.CompletedProcess[str]:
    args = [sys.executable, str(DOCTOR), str(root)]
    if skill:
        args += ["--skill", str(skill)]
    return subprocess.run(
        args, check=False, capture_output=True, text=True, encoding="utf-8"
    )


def _profile(root: Path, old: str, new: str) -> None:
    path = root / ".tientien" / "profile.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new))


def _fixture(tmp: Path) -> tuple[Path, Path]:
    skill = tmp / "skill"
    (skill / "core").mkdir(parents=True)
    (skill / "SKILL.md").write_text("Read `core/principles.md`.\n", encoding="utf-8")
    (skill / "worker.md").write_text("Brief.\n", encoding="utf-8")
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


def test_quoted_hook_path_with_space_passes(tmp_path: Path) -> None:
    root, skill = _fixture(tmp_path)
    (root / "my h.py").write_text("", encoding="utf-8")
    (root / ".claude/settings.json").write_text(
        SETTINGS.replace("h.py", "my h.py"), encoding="utf-8"
    )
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
        (lambda r, s: _profile(r, "workflow: AGENTS.md\n", ""), "missing `workflow`"),
        (
            lambda r, s: _profile(r, "templates: {plan: AGENTS.md}", "templates: {}"),
            "missing `templates.plan`",
        ),
        (
            lambda r, s: _profile(r, "authority: [AGENTS.md]", "authority:"),
            "`authority` must be a list",
        ),
        (
            lambda r, s: (r / ".claude/settings.json").write_text(SETTINGS[:-1] + ",}"),
            "settings.json: invalid JSON",
        ),
        (
            lambda r, s: _profile(r, "language: {chat: vi, files: en}", "language: {}"),
            "`language` needs `chat` and `files`",
        ),
        (
            lambda r, s: _profile(r, "plans: plans", "plans: AGENTS.md"),
            "`plans` must be a directory",
        ),
        (
            lambda r, s: (
                (r / "my plans").mkdir(),
                _profile(r, "plans: plans", 'plans: "my plans"'),
            ),
            "session hook cannot read",
        ),
        (lambda r, s: (s / "worker.md").unlink(), "missing `worker.md`"),
        (
            lambda r, s: (r / ".claude/settings.json").write_text(
                SETTINGS.replace(
                    "$CLAUDE_PROJECT_DIR/h.py", "${CLAUDE_PROJECT_DIR}/x.py"
                )
            ),
            "hook script not found `x.py`",
        ),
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


CATALOG = """\
bricks:
  ecc: {names: ["ecc:"]}
  codex: {names: ["codex:", "/codex:"], second_model: true}
hosts:
  claude-code: ["isolation:"]
capabilities:
  explore:
    - {brick: ecc, use: "ecc:code-explorer", start: model}
"""


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _with_catalog(tmp: Path) -> tuple[Path, Path]:
    root, skill = _fixture(tmp)
    _write(skill / "catalog" / "bricks.yaml", CATALOG)
    _write(skill / "SKILL.md", "Read `core/principles.md`; route `cap:explore`.\n")
    return root, skill


def test_catalog_fixture_passes(tmp_path: Path) -> None:
    root, skill = _with_catalog(tmp_path)
    _write(skill / "adapters" / "claude-code.md", "Use isolation: worktree.\n")
    result = _run(root, skill)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("rel", "text", "message"),
    [
        ("core/principles.md", "Use `ecc:orch-x`.\n", "brick name `ecc:`"),
        ("playbooks/ship.md", "Type /codex:review.\n", "brick name `/codex:`"),
        ("references/agents.md", "Set isolation: worktree.\n", "host term"),
        ("SKILL.md", "Route `cap:nope`.\n", "unknown capability `nope`"),
        (
            "catalog/bricks.yaml",
            CATALOG + "  plan:\n    - {brick: zzz, use: z}\n",
            "unknown brick `zzz`",
        ),
    ],
)
def test_engine_leak_fails(tmp_path: Path, rel: str, text: str, message: str) -> None:
    root, skill = _with_catalog(tmp_path)
    _write(skill / rel, text)
    result = _run(root, skill)
    assert result.returncode == 1
    assert message in result.stdout


def test_capability_without_catalog_fails(tmp_path: Path) -> None:
    root, skill = _fixture(tmp_path)
    _write(skill / "SKILL.md", "Route `cap:explore`.\n")
    result = _run(root, skill)
    assert result.returncode == 1
    assert "unknown capability `explore`" in result.stdout
