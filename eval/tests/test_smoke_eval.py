"""Offline smoke eval for both M3 baselines."""

import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest

# isort: split
from eval.run_eval import main

# isort: split
from eval.baselines import Passage
from eval.schema import load_samples

# isort: split
from luatgt.llm import FakeChat

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "eval"


class FixtureEmbedder:
    name = "smoke-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.tile(np.array([0.6, 0.8], dtype=np.float32), (len(texts), 1))


@pytest.mark.parametrize("config", ["B0", "B1"])
def test_smoke_eval_reports_every_group_and_colloquial_slice(
    config: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # M3 Interfaces (step 8), CI smoke eval, lines 509–512.
    git_dir = subprocess.check_output(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True
    )
    monkeypatch.setenv("GIT_DIR", git_dir.strip())
    monkeypatch.setenv("GIT_WORK_TREE", str(ROOT))
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    monkeypatch.chdir(tmp_path)

    dataset = FIXTURES / "questions.jsonl"
    samples = load_samples(dataset)
    assert sorted(sample.category for sample in samples) == list("ABCDE")
    assert sum(sample.style == "colloquial" for sample in samples) == 1
    passages = [
        Passage(row["text"], row["document_id"], tuple(row["provision_ids"]))
        for row in json.loads((FIXTURES / "passages.json").read_text(encoding="utf-8"))
    ]

    def reply(messages: list[dict[str, str]]) -> str:
        question_prompt = messages[-1]["content"].rstrip()
        return next(
            sample.gold_answer
            for sample in samples
            if question_prompt.endswith(sample.question)
        )

    reports = tmp_path / "reports"
    chat = FakeChat(reply)
    assert (
        main(
            [
                "--config",
                config,
                "--split",
                "dev",
                "--dataset",
                str(dataset),
                "--corpus",
                str(FIXTURES / "consolidated"),
                "--reports",
                str(reports),
            ],
            chat=chat,
            embedder=FixtureEmbedder(),
            passages=passages,
        )
        == 0
    )
    assert len(chat.calls) == 5
    (out_dir,) = reports.iterdir()
    assert {path.name for path in out_dir.iterdir()} == {
        "run.json",
        "results.jsonl",
        "summary.json",
        "report.md",
    }
    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary.keys() == {"A", "B", "C", "D", "E", "F", "colloquial", "all"}
    assert summary["colloquial"]["refusal_correct"]["n"] == 1
    assert summary["all"]["refusal_correct"]["n"] == 5
