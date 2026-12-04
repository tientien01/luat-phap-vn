"""Regressions for the M6a step 2 review findings."""

import json
import subprocess
from dataclasses import asdict
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import test_m6a_step2
from test_m6a_step1b_fixes import (
    CURRENT,
    DOCUMENT,
    FixedEmbedder,
    FixedReranker,
    violation,
)
from test_m6a_step2 import EMBED, QUERY, RERANK, TEXTS, FakeRuntime, write_export

from eval.run_eval import main as run_eval
from eval.schema import Sample, dump_samples
from luatgt.generation import Passage
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.embed import OnnxEmbedder
from luatgt.retrieval.rerank import OnnxReranker

runtime = test_m6a_step2.runtime


def test_one_item_per_session_call_by_default(
    tmp_path: Path, runtime: FakeRuntime
) -> None:
    # Review criterion 1, M6a backend plan Progress step 2, SPEC §8.1.
    texts = [*TEXTS, "Không chấp hành hiệu lệnh của biển báo hiệu;"]
    embed_dir = tmp_path / "embed"
    rerank_dir = tmp_path / "rerank"
    write_export(embed_dir, EMBED[2])
    write_export(rerank_dir, RERANK[2])
    assert OnnxEmbedder.BATCH == OnnxReranker.BATCH == 1
    # Let the fake accept all three rows so the assertions check the call sizes.
    runtime.batch_limit = len(texts)
    runtime.token_ids = {text: index for index, text in enumerate(texts)}
    runtime.output_rows = np.ones((len(texts), 2, 3), dtype=np.float32)

    OnnxEmbedder(embed_dir).encode(texts)

    assert [feeds["input_ids"].shape[0] for _, feeds in runtime.runs] == [1, 1, 1]

    runtime.runs.clear()
    runtime.token_ids = {(QUERY, text): index for index, text in enumerate(texts)}
    runtime.output_rows = np.zeros((len(texts), 1), dtype=np.float32)

    OnnxReranker(rerank_dir).score(QUERY, texts)

    assert [feeds["input_ids"].shape[0] for _, feeds in runtime.runs] == [1, 1, 1]


def test_no_silently_capped_token_counts(
    tmp_path: Path, runtime: FakeRuntime, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review criterion 2, M6a backend plan Approach step 2, SPEC §8.1.
    limit = 8
    short_text, capped_text = TEXTS

    def encode(text: str, *, add_special_tokens: bool = True) -> SimpleNamespace:
        assert add_special_tokens is False
        counts = {short_text: limit - 1, capped_text: limit}
        return SimpleNamespace(ids=list(range(counts[text])))

    monkeypatch.setattr(runtime, "encode", encode)
    write_export(tmp_path, EMBED[2])
    embedder = OnnxEmbedder(tmp_path, max_seq_length=limit)

    assert embedder.count_tokens(short_text) == limit - 1
    with pytest.raises(ValueError):
        embedder.count_tokens(capped_text)


@pytest.mark.parametrize("config", ["B0", "B1", "E9"])
def test_onnx_is_for_e_configs_only(
    config: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review criterion 3, M6a backend plan Approach step 2 and Progress, SPEC §11.4.
    root = Path(__file__).resolve().parents[1]
    git_dir = subprocess.check_output(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=root, text=True
    )
    monkeypatch.setenv("GIT_DIR", git_dir.strip())
    monkeypatch.setenv("GIT_WORK_TREE", str(root))
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.chdir(tmp_path)
    corpus = root / "tests" / "fixtures" / "eval" / "consolidated"
    dataset = tmp_path / "questions.jsonl"
    reports = tmp_path / "reports"
    violations = tmp_path / "violations.jsonl"
    pid = f"{DOCUMENT}#D7.K4.a"
    fine = "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng"
    answer = f"{fine} [{pid}]."
    sample = Sample(
        "m6a-test-a-01",
        "Ngày 12/08/2025, xe máy không giảm tốc độ khi qua nơi đường giao nhau bị phạt bao nhiêu?",
        date(2025, 8, 12),
        (pid,),
        answer,
        "A",
        "motorbike",
        "dev",
        "colloquial",
    )
    dump_samples([sample], dataset)
    chunk = Chunk(pid, fine, DOCUMENT, (pid,), CURRENT, None)
    record = json.dumps(asdict(violation(chunk, "motorbike")), default=date.isoformat)
    violations.write_text(record + "\n", encoding="utf-8")
    replies = iter(['{"intent": "rule_question"}'] if config == "E9" else [])
    chat = FakeChat(lambda _: next(replies, answer))

    exit_code = run_eval(
        [
            "--config",
            config,
            "--onnx",
            "int8",
            "--split",
            "dev",
            "--dataset",
            str(dataset),
            "--corpus",
            str(corpus),
            "--reports",
            str(reports),
            "--violations",
            str(violations),
        ],
        chat=chat,
        embedder=FixedEmbedder(),
        passages=[Passage(fine, DOCUMENT, (pid,))],
        chunks=[chunk],
        graph={},
        reranker=FixedReranker(),
    )

    report_files = [path for path in reports.rglob("*") if path.is_file()]
    if config == "E9":
        assert exit_code == 0
        assert chat.calls
        assert list(reports.glob("*/run.json"))
    else:
        assert (exit_code, len(chat.calls), report_files) == (1, 0, [])
