"""Model loading for the reranker benchmark (plan M10 step 2)."""

import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from eval import run_agent_eval
from eval.rerank_bench import PhoTokens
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
