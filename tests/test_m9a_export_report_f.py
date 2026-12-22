"""M9a step 1: HuggingFace export, report slices and run_eval with group F
(contract section 7).

Sources: docs/product/evaluation.md section 11.6 (v3 on HuggingFace, group F
fields), the F contract section 7.
"""

import dataclasses
import json
import subprocess
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

# isort: split
from eval.gold_total import GoldRow

from eval.baselines import Passage
from eval.export_hf import GROUP_NAMES
from eval.export_hf import main as export_main
from eval.report import summarize
from eval.run_eval import Result
from eval.run_eval import main as run_main
from eval.schema import Sample, dump_samples, load_samples
from tests.test_eval_split import BASE
from tests.test_m9a_schema_f import D168, f_sample

# isort: split
from luatgt.llm import FakeChat

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "eval"
REPO = "someone/LuatGT-TemporalQA"
ROW_KEYS = [f.name for f in dataclasses.fields(GoldRow)]


def _f(i: int, split: str) -> Sample:
    rows = tuple(
        GoldRow(f"{D168}#D{i}.K{k}.a", 800_000 * k, 1_000_000 * k, 2 * k, None, None)
        for k in (1, 2)
    )
    return f_sample(rows, sid=f"F{i:03d}", split=split)


def _pool() -> list[Sample]:
    return [
        replace(BASE, id="A001", gold_provision_ids=(f"{D168}#D6.K4.b",)),
        replace(
            BASE,
            id="E001",
            category="E",
            split="test",
            gold_provision_ids=(),
            vehicle_type=None,
        ),
        _f(11, "dev"),
        _f(12, "dev"),
        _f(13, "test"),
    ]


def _export(tmp_path: Path) -> tuple[int, Path, list[Sample]]:
    pool = _pool()
    data = tmp_path / "v3.jsonl"
    dump_samples(pool, data)
    out = tmp_path / "hf"
    return export_main([str(data), "--out", str(out), "--repo", REPO]), out, pool


def test_group_names_gain_f() -> None:
    assert GROUP_NAMES["F"] == "Multi-violation totals"


def test_exported_f_rows_carry_gold_rows_and_gold_total(tmp_path: Path) -> None:
    code, out, pool = _export(tmp_path)
    assert code == 0
    for name in ("dev", "test"):
        path = out / "data" / f"{name}.jsonl"
        assert load_samples(path) == [s for s in pool if s.split == name]
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["category"] == "F":
                assert [list(r) for r in row["gold_rows"]] == [ROW_KEYS] * 2
                assert list(row["gold_total"]) == ["fine_min", "fine_max", "points"]
            else:
                assert "gold_rows" not in row and "gold_total" not in row


def test_exported_non_f_rows_are_byte_identical_to_dump_samples(
    tmp_path: Path,
) -> None:
    _, out, pool = _export(tmp_path)
    a = tmp_path / "a.jsonl"
    dump_samples([s for s in pool if s.category == "A"], a)
    assert a.read_text(encoding="utf-8") in (out / "data" / "dev.jsonl").read_text(
        encoding="utf-8"
    )


def test_card_counts_group_f_per_split(tmp_path: Path) -> None:
    _, out, _ = _export(tmp_path)
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "| F | Multi-violation totals | 2 | 1 |" in card
    assert "| | Total | 3 | 2 |" in card


def test_export_still_refuses_a_clause_in_both_splits(tmp_path: Path) -> None:
    pool = [_f(11, "dev"), _f(11, "test")]
    pool[1] = replace(pool[1], id="F099")
    data = tmp_path / "bad.jsonl"
    dump_samples(pool, data)
    assert export_main([str(data), "--out", str(tmp_path / "hf")]) == 1


def _result(sample: Sample, scores: dict[str, float | None]) -> Result:
    return Result(sample, "answer", (), (), scores, False)


def test_summarize_has_an_f_slice_that_counts_only_group_f() -> None:
    f1, f2 = _f(11, "dev"), _f(12, "dev")
    a = _pool()[0]
    rows = [
        _result(f1, {"refusal_correct": 1.0, "recall@5": 1.0}),
        _result(f2, {"refusal_correct": 1.0, "recall@5": 0.0}),
        _result(a, {"refusal_correct": 1.0, "fine_accuracy": 1.0}),
    ]
    summary = summarize(rows, seed=0)
    assert summary.keys() == {"A", "B", "C", "D", "E", "F", "colloquial", "all"}
    assert summary["F"]["recall@5"]["n"] == 2
    assert summary["F"]["recall@5"]["point"] == 0.5
    assert summary["F"]["refusal_correct"]["n"] == 2
    assert "fine_accuracy" not in summary["F"]
    assert summary["A"]["refusal_correct"]["n"] == 1
    assert summary["all"]["refusal_correct"]["n"] == 3


def test_summarize_f_in_colloquial_slice() -> None:
    f1 = replace(_f(11, "dev"), style="colloquial")
    summary = summarize([_result(f1, {"refusal_correct": 1.0})], seed=0)
    assert summary["colloquial"]["refusal_correct"]["n"] == 1
    assert summary["F"]["refusal_correct"]["n"] == 1


class FixtureEmbedder:
    name = "smoke-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.tile(np.array([0.6, 0.8], dtype=np.float32), (len(texts), 1))


def test_run_eval_runs_on_a_dataset_with_f_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # contract section 7: F rows get refusal and retrieval metrics only
    git_dir = subprocess.check_output(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True
    )
    monkeypatch.setenv("GIT_DIR", git_dir.strip())
    monkeypatch.setenv("GIT_WORK_TREE", str(ROOT))
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    monkeypatch.chdir(tmp_path)

    samples = load_samples(FIXTURES / "questions.jsonl")
    rows = (
        GoldRow("168/2024/NĐ-CP#D6.K4.b", 2_000_000, 3_000_000, 2, None, None),
        GoldRow("168/2024/NĐ-CP#D7.K7.d", 4_000_000, 6_000_000, 4, None, None),
    )
    f = f_sample(rows, sid="F001", style="legal")
    dataset = tmp_path / "v3.jsonl"
    dump_samples([*samples, f], dataset)
    passages = [
        Passage(row["text"], row["document_id"], tuple(row["provision_ids"]))
        for row in json.loads((FIXTURES / "passages.json").read_text(encoding="utf-8"))
    ]
    everyone = [*samples, f]

    def reply(messages: list[dict[str, str]]) -> str:
        prompt = messages[-1]["content"].rstrip()
        return next(s.gold_answer for s in everyone if prompt.endswith(s.question))

    chat = FakeChat(reply)
    reports = tmp_path / "reports"
    code = run_main(
        [
            "--config", "B0",
            "--split", "dev",
            "--dataset", str(dataset),
            "--corpus", str(FIXTURES / "consolidated"),
            "--reports", str(reports),
        ],
        chat=chat,
        embedder=FixtureEmbedder(),
        passages=passages,
    )  # fmt: skip
    assert code == 0
    assert len(chat.calls) == 6
    (out_dir,) = reports.iterdir()
    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary.keys() == {"A", "B", "C", "D", "E", "F", "colloquial", "all"}
    assert summary["F"]["refusal_correct"]["n"] == 1
    assert "fine_accuracy" not in summary["F"]
    assert summary["all"]["refusal_correct"]["n"] == 6
