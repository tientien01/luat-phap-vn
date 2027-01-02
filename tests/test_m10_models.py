"""Model loading for the reranker benchmark (plan M10 step 2)."""

import hashlib
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from eval import rerank_bench, run_agent_eval
from eval.rerank_bench import Case, PhoTokens
from luatgt.retrieval.embed import load_onnx


@pytest.mark.parametrize("threads", [None, 2])
def test_load_onnx_caps_threads_only_when_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, threads: int | None
) -> None:
    for name in ("model.onnx", "tokenizer.json"):
        (tmp_path / name).touch()
    (tmp_path / "export.json").write_text(json.dumps({"model": "m"}), encoding="utf-8")
    seen: dict[str, Any] = {}
    tok = SimpleNamespace(
        enable_truncation=lambda **_: None, enable_padding=lambda **_: None
    )
    fakes = {
        "onnxruntime": SimpleNamespace(
            SessionOptions=SimpleNamespace,
            InferenceSession=lambda path, **kwargs: seen.update(kwargs),
        ),
        "tokenizers": SimpleNamespace(
            Tokenizer=SimpleNamespace(from_file=lambda path: tok)
        ),
    }
    monkeypatch.setattr(importlib, "import_module", fakes.__getitem__)
    load_onnx(tmp_path, 512, threads)
    options = seen.get("sess_options")
    assert (options.intra_op_num_threads if options else None) == threads


def test_phoranker_ids_beyond_the_model_become_unknown() -> None:
    encoded = SimpleNamespace(ids=[0, 64000, 64001, 66118], attention_mask=[1] * 4)
    inner = SimpleNamespace(encode_batch=lambda pairs: [encoded])
    (got,) = PhoTokens(inner).encode_batch([("a", "b")])
    assert got.ids == [0, 64000, 3, 3]
    assert got.attention_mask == [1] * 4


@pytest.mark.parametrize(
    ("reranker", "previous", "message"),
    [
        ("lupe", False, "clean tree"),
        ("distill-2", False, "clean tree"),
        ("distill-2", True, "already ran"),
    ],
)
def test_each_finalist_can_run_on_test_only_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reranker: str,
    previous: bool,
    message: str,
) -> None:
    # M10 step 6 and evaluation §11.4 allow one test run per finalist.
    monkeypatch.setattr(run_agent_eval, "_dirty", lambda: True)
    monkeypatch.setattr(run_agent_eval, "_git", lambda *_: "abc")
    if previous:
        dataset = Path("eval/data/luatgt-temporalqa-v3.jsonl")
        record = {
            "config": "A41-distill-2",
            "split": "test",
            "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
        }
        report = tmp_path / "A41-distill-2-test-20270101T000000Z"
        report.mkdir()
        (report / "run.json").write_text(json.dumps(record), encoding="utf-8")
    argv = [
        "--config",
        "A41",
        "--split",
        "test",
        "--reranker",
        reranker,
        "--reports",
        str(tmp_path),
    ]
    assert run_agent_eval.main(argv) == 1
    assert message in capsys.readouterr().err


def test_timing_skips_only_distilled_models_not_exported_yet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "models/onnx/distill-1").mkdir(parents=True)
    names = rerank_bench.to_time()
    assert "distill-1" in names and "distill-0" not in names
    assert {"bge", "lupe"} <= set(names)  # a missing baseline must fail, not vanish


def test_report_compares_a_distilled_model_with_lupe_and_bge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rerank_bench, "WORK", tmp_path)
    monkeypatch.setattr(rerank_bench, "reference_gap", lambda *_: {})
    cases = [
        Case(f"{g}{n}", g, "formal", "fast", "q", ("x", "y"), (("p",), ("w",)), ("p",))
        for g in "AE"
        for n in range(2)
    ]
    path = tmp_path / "cases.jsonl"
    rerank_bench.write_cases(path, cases)
    right, wrong = [0.9, 0.1], [0.1, 0.9]
    ranked = {
        "bge": [right, right],
        "lupe": [wrong, wrong],
        "distill-0": [right, wrong],
    }
    for name, scores in ranked.items():
        body = {
            "cases_sha256": rerank_bench._sha(path),
            "model": name,
            "scores": scores * 2,
        }
        (tmp_path / f"scores-{name}.json").write_text(
            json.dumps(body), encoding="utf-8"
        )
    rerank_bench.report(path, tmp_path / "out", tmp_path)
    summary = json.loads((tmp_path / "out/summary.json").read_text(encoding="utf-8"))
    cell = summary["slices"]["fast A"]["pool 10"]
    assert cell["distill-0"]["hit@1"]["minus_served"][0] == pytest.approx(-0.5)
    assert cell["distill-0"]["hit@1"]["minus_student"][0] == pytest.approx(0.5)
    assert "minus_student" not in cell["bge"]["hit@1"]


def _write_run(work: Path, cases: list[Case], models: dict[str, list[float]]) -> Path:
    """One scores file per model, the same scores for every case."""
    path = work / "cases.jsonl"
    rerank_bench.write_cases(path, cases)
    for name, scores in models.items():
        body = {
            "cases_sha256": rerank_bench._sha(path),
            "model": f"{name}@weights-1",
            "scores": [scores] * len(cases),
        }
        (work / f"scores-{name}.json").write_text(json.dumps(body), encoding="utf-8")
    return path


def test_report_compares_with_lupe_on_the_same_pool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rerank_bench, "WORK", tmp_path)
    monkeypatch.setattr(rerank_bench, "reference_gap", lambda *_: {})
    # the answer is the 11th candidate: only a pool above 10 can bring it up
    ids = (*((f"w{i}",) for i in range(10)), ("p",))
    cases = [
        Case(f"{g}{n}", g, "formal", "fast", "q", ("x",) * 11, ids, ("p",))
        for g in "AE"
        for n in range(2)
    ]
    best_last = [0.1] * 10 + [0.9]
    models = {"bge": best_last, "lupe": best_last, "distill-0": best_last}
    path = _write_run(tmp_path, cases, models)
    rerank_bench.report(path, tmp_path / "out", tmp_path)
    summary = json.loads((tmp_path / "out/summary.json").read_text(encoding="utf-8"))
    cell = summary["slices"]["fast A"]["pool 20"]["distill-0"]
    assert cell["hit@1"]["minus_served"][0] == pytest.approx(1.0)  # served: pool 10
    assert cell["hit@1"]["minus_student"][0] == pytest.approx(0.0)  # same scores


def test_report_rejects_a_timing_of_other_weights(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rerank_bench, "WORK", tmp_path)
    monkeypatch.setattr(rerank_bench, "reference_gap", lambda *_: {})
    cases = [
        Case(f"{g}0", g, "formal", "fast", "q", ("x", "y"), (("p",), ("w",)), ("p",))
        for g in "AE"
    ]
    path = _write_run(tmp_path, cases, {"bge": [0.9, 0.1], "distill-0": [0.9, 0.1]})
    timing = {
        "cases_sha256": rerank_bench._sha(path),
        "names": {"bge": "bge@weights-1", "distill-0": "distill-0@weights-2"},
    }
    (tmp_path / "time.json").write_text(json.dumps(timing), encoding="utf-8")
    with pytest.raises(SystemExit, match="distill-0"):
        rerank_bench.report(path, tmp_path / "out", tmp_path)
