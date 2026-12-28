"""Model loading for the reranker benchmark (plan M10 step 2)."""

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


def test_a_candidate_reranker_never_runs_on_the_test_split(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["--config", "A41", "--split", "test", "--reranker", "lupe"]
    assert run_agent_eval.main(argv) == 1
    assert "dev only" in capsys.readouterr().err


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
