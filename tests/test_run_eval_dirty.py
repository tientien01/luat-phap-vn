"""A8 (plan m8-rule-sanction-and-backlog): dirty-tree guard for test runs."""

import subprocess
from pathlib import Path

import pytest

from eval import run_eval

pytestmark = pytest.mark.real_dirty_check


def _repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"):
        monkeypatch.delenv(var, raising=False)
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], check=True)
    (tmp_path / "code.py").write_text("x = 1\n")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "init"], check=True)
    monkeypatch.setattr(run_eval, "ROOT", tmp_path)
    return tmp_path


def test_run_folders_are_not_dirty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _repo(tmp_path, monkeypatch)
    (repo / "eval" / "reports" / "E11-dev-x").mkdir(parents=True)
    (repo / "eval" / "reports" / "E11-dev-x" / "run.json").write_text("{}")
    assert run_eval._dirty() is False


@pytest.mark.parametrize("change", ["edit", "untracked"])
def test_code_changes_are_dirty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    repo = _repo(tmp_path, monkeypatch)
    name = "code.py" if change == "edit" else "new.py"
    (repo / name).write_text("x = 2\n")
    assert run_eval._dirty() is True


def test_test_split_refuses_dirty_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(run_eval, "_dirty", lambda: True)
    argv = ["--config", "B0", "--split", "test", "--allow-test-rerun"]
    corpus = tmp_path / "corpus"  # data/processed/ is gitignored: absent in CI
    corpus.mkdir()
    (corpus / "doc.json").write_text('{"versions": []}', encoding="utf-8")
    argv += ["--reports", str(tmp_path / "reports"), "--corpus", str(corpus)]
    assert run_eval.main(argv) == 1
    assert "uncommitted changes" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()
