"""tt_guard flags files a role may not touch; tt_run picks sandbox and worktree."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / ".claude/skills/tientien-mode/scripts"
LEVELS = {
    "scout": "read-only",
    "skeptic": "run-only",
    "test-author": "tests-only",
    "builder": "write-own-scope",
}


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _repo(tmp_path: Path, roles: str = "roles: {}\n") -> Path:
    root = tmp_path / "repo"
    (root / "skill" / "roles").mkdir(parents=True)
    (root / "skill" / "worker.md").write_text("rules\n", encoding="utf-8")
    for name, level in LEVELS.items():
        (root / "skill" / "roles" / f"{name}.md").write_text(
            f"---\nname: {name}\ndescription: d\ntools: {level}\n---\n\nJob.\n",
            encoding="utf-8",
        )
    (root / ".tientien").mkdir()
    (root / ".tientien" / "profile.yaml").write_text(roles, encoding="utf-8")
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_app.py").write_text("def test(): ...\n", encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def _script(name: str, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *args, "--skill", str(root / "skill")]
        if name == "tt_run.py"
        else [
            sys.executable,
            str(SCRIPTS / name),
            "--skill",
            str(root / "skill"),
            *args,
        ],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _snapshot(root: Path) -> Path:
    before = root.parent / "before.json"
    before.write_text(_script("tt_guard.py", root, "snapshot").stdout, "utf-8")
    return before


def test_read_only_role_may_not_touch_files(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")  # user's WIP
    before = _snapshot(root)
    (root / "notes.md").write_text("scratch\n", encoding="utf-8")

    result = _script("tt_guard.py", root, "check", "scout", str(before))

    assert result.returncode == 1
    assert "notes.md: a read-only role may not change files" in result.stdout
    assert "src/app.py" not in result.stdout  # untouched pre-existing change


def test_tests_only_role_stays_in_tests(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    before = _snapshot(root)
    (root / "tests" / "test_new.py").write_text("def test(): ...\n", "utf-8")

    ok = _script("tt_guard.py", root, "check", "test-author", str(before))
    (root / "src" / "app.py").write_text("x = 3\n", encoding="utf-8")
    bad = _script("tt_guard.py", root, "check", "test-author", str(before))

    assert ok.returncode == 0, ok.stdout
    assert bad.returncode == 1
    assert "src/app.py: outside the allowed scope" in bad.stdout


def test_tests_only_allow_adds_to_the_tests_globs(tmp_path: Path) -> None:
    # friction 2026-12-02: --allow used to replace the profile's tests globs
    root = _repo(tmp_path)
    before = _snapshot(root)
    (root / "tests" / "test_new.py").write_text("def test(): ...\n", "utf-8")
    (root / "fixtures.json").write_text("{}\n", "utf-8")

    args = ["check", "test-author", str(before), "--allow", "fixtures.json"]
    result = _script("tt_guard.py", root, *args)

    assert result.returncode == 0, result.stdout


def test_builder_commit_to_protected_tests_is_caught(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    before = _snapshot(root)
    (root / "src" / "app.py").write_text("x = 4\n", encoding="utf-8")
    (root / "tests" / "test_app.py").write_text("def test(): pass\n", "utf-8")
    _git(root, "commit", "-q", "-am", "builder")

    args = ["check", "builder", str(before), "--allow", "src/*"]
    ok = _script("tt_guard.py", root, *args)
    bad = _script("tt_guard.py", root, *args, "--protect", "tests/*")

    assert "src/app.py" not in bad.stdout
    assert "tests/test_app.py: protected" in bad.stdout
    assert ok.returncode == 1  # tests/ is outside --allow src/* as well
    assert bad.returncode == 1


def _cmd(result: subprocess.CompletedProcess[str]) -> list[str]:
    assert result.returncode == 0, result.stderr
    return list(json.loads(result.stdout)["cmd"])


def test_run_read_only_with_model_and_effort(tmp_path: Path) -> None:
    root = _repo(tmp_path, "roles:\n  scout: codex:gpt-x@high\n")
    card = root.parent / "card.md"
    card.write_text("Find X.\n", encoding="utf-8")

    cmd = _cmd(_script("tt_run.py", root, "scout", str(card), "--dry-run"))

    assert cmd[1:5] == ["exec", "-s", "read-only", "-C"]
    assert Path(cmd[5]).resolve() == root.resolve()
    assert cmd[6:] == ["-m", "gpt-x", "-c", 'model_reasoning_effort="high"', "-"]


def test_run_write_role_needs_linked_worktree(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    card = root.parent / "card.md"
    card.write_text("Build X.\n", encoding="utf-8")
    tree = tmp_path / "wt"
    _git(root, "worktree", "add", "-q", str(tree), "-b", "tt/builder")

    no_cwd = _script("tt_run.py", root, "builder", str(card), "--dry-run")
    main = _script(
        "tt_run.py", root, "builder", str(card), "--cwd", str(root), "--dry-run"
    )
    cmd = _cmd(
        _script(
            "tt_run.py", root, "builder", str(card), "--cwd", str(tree), "--dry-run"
        )
    )

    assert no_cwd.returncode == 2
    assert main.returncode == 2
    assert "linked worktree" in main.stderr
    assert cmd[2:4] == ["-s", "workspace-write"]
    assert Path(cmd[5]).resolve() == tree.resolve()


def test_run_only_uses_a_throwaway_worktree(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    card = root.parent / "card.md"
    card.write_text("Attack X.\n", encoding="utf-8")

    cmd = _cmd(_script("tt_run.py", root, "skeptic", str(card), "--dry-run"))

    assert cmd[2:4] == ["-s", "workspace-write"]
    assert "tt-run-" in cmd[5]
    assert not Path(cmd[5]).parent.exists()  # dry run leaves no temp dir
