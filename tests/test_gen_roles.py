"""gen_roles keeps per-vendor agents in sync with roles/ and maps tools and models."""

import subprocess
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GEN = REPO / ".claude/skills/tientien-mode/scripts/gen_roles.py"

ROLE = """---
name: {name}
description: Does {name} things.
tools: {tools}
---

Job: {name}.
"""


def _run(
    root: Path, *extra: str, skill: Path | None = None
) -> subprocess.CompletedProcess[str]:
    args = [sys.executable, str(GEN), str(root), *extra]
    if skill:
        args += ["--skill", str(skill)]
    return subprocess.run(
        args, check=False, capture_output=True, text=True, encoding="utf-8"
    )


def _fixture(tmp_path: Path, roles: dict[str, str], profile: str) -> Path:
    skill = tmp_path / "skill"
    (skill / "roles").mkdir(parents=True)
    (skill / "worker.md").write_text("rules\n", encoding="utf-8")
    for name, tools in roles.items():
        (skill / "roles" / f"{name}.md").write_text(
            ROLE.format(name=name, tools=tools), encoding="utf-8"
        )
    (tmp_path / ".tientien").mkdir()
    (tmp_path / ".tientien" / "profile.yaml").write_text(profile, encoding="utf-8")
    return skill


def test_repo_agents_are_up_to_date() -> None:
    result = _run(REPO, "--check")
    assert result.returncode == 0, result.stdout + result.stderr


def test_generates_both_vendors(tmp_path: Path) -> None:
    skill = _fixture(
        tmp_path,
        {"scout": "read-only", "builder": "write-own-scope"},
        "roles:\n  scout: claude-haiku\n  builder: [codex, claude]\n",
    )

    assert _run(tmp_path, skill=skill).returncode == 0

    scout = (tmp_path / ".claude/agents/tt-scout.md").read_text(encoding="utf-8")
    assert "tools: Read, Grep, Glob\n" in scout
    assert "model: haiku\n" in scout
    builder = (tmp_path / ".claude/agents/tt-builder.md").read_text(encoding="utf-8")
    assert "Edit, Write, Bash" in builder
    assert "model: inherit\n" in builder
    codex = tomllib.loads(
        (tmp_path / ".codex/agents/tt-builder.toml").read_text(encoding="utf-8")
    )
    assert codex["name"] == "tt-builder"
    assert (
        "Permissions: edit files in the task card's scope"
        in codex["developer_instructions"]
    )
    assert "skill/worker.md" in codex["developer_instructions"]


def test_codex_model_and_effort(tmp_path: Path) -> None:
    skill = _fixture(
        tmp_path,
        {"skeptic": "run-only"},
        "roles:\n  skeptic: [codex:gpt-x@high, claude-sonnet]\n",
    )

    assert _run(tmp_path, skill=skill).returncode == 0

    codex = tomllib.loads(
        (tmp_path / ".codex/agents/tt-skeptic.toml").read_text(encoding="utf-8")
    )
    assert codex["model"] == "gpt-x"
    assert codex["model_reasoning_effort"] == "high"
    claude = (tmp_path / ".claude/agents/tt-skeptic.md").read_text(encoding="utf-8")
    assert "model: sonnet\n" in claude


def test_rejects_unknown_effort(tmp_path: Path) -> None:
    skill = _fixture(
        tmp_path, {"skeptic": "run-only"}, "roles:\n  skeptic: codex@max\n"
    )

    result = _run(tmp_path, skill=skill)

    assert result.returncode != 0
    assert "effort" in result.stderr


def test_check_reports_stale(tmp_path: Path) -> None:
    skill = _fixture(tmp_path, {"scout": "read-only"}, "roles: {}\n")
    _run(tmp_path, skill=skill)
    (skill / "roles" / "scout.md").write_text(
        ROLE.format(name="scout", tools="run-only"), encoding="utf-8"
    )

    result = _run(tmp_path, "--check", skill=skill)

    assert result.returncode == 1
    assert "stale .claude/agents/tt-scout.md" in result.stdout


def test_rejects_unknown_tools_level(tmp_path: Path) -> None:
    skill = _fixture(tmp_path, {"scout": "everything"}, "roles: {}\n")

    result = _run(tmp_path, skill=skill)

    assert result.returncode != 0
    assert "need name, description, tools" in result.stderr
