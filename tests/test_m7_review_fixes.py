"""M7 steps 1-3 review fixes: v1 is never overwritten; --rerank-with is E10's."""

from pathlib import Path

import pytest

# isort: split
from eval.build_dataset import main as build_main
from eval.run_eval import main as run_main
from eval.schema import dump_samples, load_samples
from tests.test_eval_split import BASE


def test_build_refuses_out_equal_to_base(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = tmp_path / "v1.jsonl"
    dump_samples([BASE], base)
    before = base.read_bytes()
    folder = tmp_path / "drafts"
    folder.mkdir()
    dump_samples([], folder / "drafts.jsonl")
    (folder / "review.md").write_text("", encoding="utf-8")
    argv = ["--drafts", str(folder), "--out", str(base), "--base", str(base)]
    assert build_main(argv) == 1
    assert "same file as --base" in capsys.readouterr().err
    assert base.read_bytes() == before and load_samples(base) == [BASE]


def test_rerank_with_is_rejected_for_other_configs(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["--config", "E9", "--split", "dev", "--rerank-with", "max"]
    assert run_main(argv) == 1
    assert "E10 only" in capsys.readouterr().err
