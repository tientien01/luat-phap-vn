"""Acceptance tests for the M6a step 2 ONNX runtime classes."""

import importlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

EMBED = ("luatgt.retrieval.embed", "OnnxEmbedder", "BAAI/bge-m3", 512)
RERANK = ("luatgt.retrieval.rerank", "OnnxReranker", "BAAI/bge-reranker-v2-m3", 1024)
RUNTIMES = [pytest.param(*EMBED, id="embedder"), pytest.param(*RERANK, id="reranker")]
REVISION = "test-revision"
EXPORT_FILES = ("model.onnx", "tokenizer.json", "export.json")
DEFAULT_INPUTS = ("input_ids", "attention_mask")
QUERY = "Mức phạt vượt đèn đỏ?"
# Excerpts already used in test_retrieval_rerank.py.
TEXTS = [
    "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;",
    "Dừng xe, đỗ xe trên cầu;",
]


def write_export(directory: Path, model: str, precision: str = "int8") -> None:
    directory.mkdir(exist_ok=True)
    (directory / "model.onnx").touch()
    (directory / "tokenizer.json").touch()
    (directory / "export.json").write_text(
        json.dumps({"model": model, "revision": REVISION, "precision": precision}),
        encoding="utf-8",
    )


class FakeRuntime:
    def __init__(self) -> None:
        self.model_paths: list[str] = []
        self.tokenizer_paths: list[str] = []
        self.truncation: list[int] = []
        self.padding_calls = 0
        self.batches: list[list[str | tuple[str, str]]] = []
        self.encodes: list[tuple[str, bool]] = []
        self.runs: list[tuple[None, dict[str, np.ndarray]]] = []
        self.input_names = DEFAULT_INPUTS
        self.token_ids: dict[str | tuple[str, str], int] = {}
        self.output_rows = np.array([])
        self.batch_limit = 0

    def configure_batch(self, cls, batch_size, monkeypatch):
        assert type(cls.BATCH) is int and cls.BATCH > 0
        if batch_size is not None:
            monkeypatch.setattr(cls, "BATCH", batch_size)
        self.batch_limit = cls.BATCH if batch_size is None else batch_size

    def session(self, path: str, *args: object, **kwargs: object) -> "FakeRuntime":
        self.model_paths.append(path)
        return self

    def from_file(self, path: str) -> "FakeRuntime":
        self.tokenizer_paths.append(path)
        return self

    def enable_truncation(self, *, max_length: int, **kwargs: object) -> None:
        self.truncation.append(max_length)

    def enable_padding(self, **kwargs: object) -> None:
        self.padding_calls += 1

    def encode_batch(self, items: list[str | tuple[str, str]]) -> list[SimpleNamespace]:
        assert isinstance(items, list)
        assert 0 < len(items) <= self.batch_limit, "encode_batch exceeded BATCH"
        self.batches.append(items.copy())
        return [
            SimpleNamespace(
                ids=[self.token_ids[item], 0],
                attention_mask=[1, 0],
            )
            for item in items
        ]

    def encode(self, text: str, *, add_special_tokens: bool = True) -> SimpleNamespace:
        self.encodes.append((text, add_special_tokens))
        return SimpleNamespace(ids=[101, 7, 11, 102] if add_special_tokens else [7, 11])

    def get_inputs(self) -> list[SimpleNamespace]:
        return [SimpleNamespace(name=name) for name in self.input_names]

    def run(self, outputs: None, feeds: dict[str, np.ndarray]) -> list[np.ndarray]:
        self.runs.append((outputs, feeds))
        token_ids = feeds["input_ids"][:, 0]
        assert 0 < len(token_ids) <= self.batch_limit, "session.run exceeded BATCH"
        return [self.output_rows[token_ids], np.array([-999.0])]


@pytest.fixture
def runtime(monkeypatch: pytest.MonkeyPatch) -> FakeRuntime:
    fake = FakeRuntime()
    monkeypatch.setitem(
        sys.modules, "onnxruntime", SimpleNamespace(InferenceSession=fake.session)
    )
    monkeypatch.setitem(sys.modules, "tokenizers", SimpleNamespace(Tokenizer=fake))
    return fake


@pytest.fixture(
    params=[pytest.param(None, id="default"), pytest.param(1, id="batch-1")]
)
def batch_size(request):
    return request.param


@pytest.mark.parametrize("module, class_name, model, limit", RUNTIMES)
def test_lazy_imports(module, class_name, model, limit, tmp_path, runtime, monkeypatch):
    # Task card 1, Lazy imports; SPEC §8.1 and §8.6, API runtime dependencies.
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import importlib
import sys

class BlockRuntimeImports:
    def find_spec(self, fullname, path=None, target=None):
        if fullname in {"onnxruntime", "tokenizers", "torch"}:
            raise AssertionError(f"Unexpected import of {fullname}")

sys.meta_path.insert(0, BlockRuntimeImports())
importlib.import_module(sys.argv[1])
""",
            module,
        ],
        check=True,
    )
    cls = getattr(importlib.import_module(module), class_name)
    write_export(tmp_path, model)
    import_module = importlib.import_module
    imports = []

    def track_import(name, package=None):
        imports.append(name)
        return import_module(name, package)

    monkeypatch.setattr(importlib, "import_module", track_import)
    cls(tmp_path)
    assert {"onnxruntime", "tokenizers"} <= set(imports)


@pytest.mark.parametrize("module, class_name, model, limit", RUNTIMES)
def test_files(module, class_name, model, limit, tmp_path, runtime):
    # Task card 2, Files; M6a backend plan, Approach step 2.
    cls = getattr(importlib.import_module(module), class_name)
    write_export(tmp_path, model)
    cls(tmp_path)
    assert runtime.model_paths == [str(tmp_path / "model.onnx")]
    assert runtime.tokenizer_paths == [str(tmp_path / "tokenizer.json")]

    for missing in EXPORT_FILES:
        path = tmp_path / missing
        path.unlink()
        with pytest.raises(FileNotFoundError) as exc:
            cls(tmp_path)
        assert exc.value.filename == str(path) or str(path) in str(exc.value)
        write_export(tmp_path, model)


def test_names(tmp_path, runtime):
    # Task card 3, Names; SPEC §8.1, embedding consistency.
    from luatgt.retrieval.embed import OnnxEmbedder
    from luatgt.retrieval.rerank import OnnxReranker

    for precision in ("fp32", "int8"):
        embed_dir = tmp_path / "embed"
        write_export(embed_dir, EMBED[2], precision)
        embed_name = f"{EMBED[2]}@{REVISION}"
        assert OnnxEmbedder(embed_dir).name == f"{embed_name}#onnx-{precision}"
        assert OnnxEmbedder(embed_dir, max_seq_length=256).name == (
            f"{embed_name}#max256#onnx-{precision}"
        )

        rerank_dir = tmp_path / "rerank"
        write_export(rerank_dir, RERANK[2], precision)
        rerank_name = f"{RERANK[2]}@{REVISION}"
        assert (
            OnnxReranker(rerank_dir).name == f"{rerank_name}#max1024#onnx-{precision}"
        )
        assert OnnxReranker(rerank_dir, max_length=256).name == (
            f"{rerank_name}#max256#onnx-{precision}"
        )


@pytest.mark.parametrize("module, class_name, model, limit", RUNTIMES)
@pytest.mark.parametrize("has_token_types", [False, True])
def test_tokenizer_use(
    module,
    class_name,
    model,
    limit,
    has_token_types,
    tmp_path,
    runtime,
    batch_size,
    monkeypatch,
):
    # Task card 4, Tokenizer use; M6a backend plan, Approach step 2.
    # Batch update task card, tokenizer and session call limits and input order.
    cls = getattr(importlib.import_module(module), class_name)
    runtime.configure_batch(cls, batch_size, monkeypatch)
    write_export(tmp_path, model)
    if has_token_types:
        runtime.input_names = ("token_type_ids", *DEFAULT_INPUTS)
    expected_limit = 256 if has_token_types else limit
    if module == EMBED[0]:
        expected_items = TEXTS
        runtime.token_ids = {item: index for index, item in enumerate(expected_items)}
        runtime.output_rows = np.ones((len(TEXTS), 2, 3), dtype=np.float32)
        embedder = (
            cls(tmp_path, max_seq_length=256) if has_token_types else cls(tmp_path)
        )
        embedder.encode(TEXTS)
    else:
        expected_items = [(QUERY, text) for text in TEXTS]
        runtime.token_ids = {item: index for index, item in enumerate(expected_items)}
        runtime.output_rows = np.zeros((len(TEXTS), 1), dtype=np.float32)
        reranker = cls(tmp_path, max_length=256) if has_token_types else cls(tmp_path)
        reranker.score(QUERY, TEXTS)

    assert runtime.truncation == [expected_limit]
    assert runtime.padding_calls >= 1
    assert [item for batch in runtime.batches for item in batch] == expected_items
    for batch, (outputs, feeds) in zip(runtime.batches, runtime.runs, strict=True):
        assert outputs is None
        assert set(feeds) == set(runtime.input_names)
        assert all(feed.dtype == np.int64 for feed in feeds.values())
        np.testing.assert_array_equal(
            feeds["input_ids"], [[runtime.token_ids[item], 0] for item in batch]
        )
        np.testing.assert_array_equal(feeds["attention_mask"], [[1, 0]] * len(batch))
        if has_token_types:
            np.testing.assert_array_equal(
                feeds["token_type_ids"], [[0, 0]] * len(batch)
            )


def test_embedder_math(tmp_path, runtime, batch_size, monkeypatch):
    # Task card 5, Embedder math; SPEC §8.1, embedding consistency.
    # Batch update task card, output rows and input order across calls.
    from luatgt.retrieval.embed import OnnxEmbedder

    write_export(tmp_path, EMBED[2])
    runtime.configure_batch(OnnxEmbedder, batch_size, monkeypatch)
    embedder = OnnxEmbedder(tmp_path)
    texts = [f"{TEXTS[i % len(TEXTS)]} ({i})" for i in range(runtime.batch_limit + 1)]
    runtime.token_ids = {text: i for i, text in enumerate(texts)}
    cls_rows = np.column_stack((np.arange(1, len(texts) + 1), np.full(len(texts), 3)))
    other_rows = np.tile([0, 10], (len(texts), 1))
    runtime.output_rows = np.stack((cls_rows, other_rows), axis=1).astype(np.float32)
    expected = cls_rows / np.linalg.norm(cls_rows, axis=1, keepdims=True)

    vectors = embedder.encode(texts)
    assert vectors.shape == (len(texts), 2)
    assert vectors.dtype == np.float32
    np.testing.assert_allclose(vectors, expected, rtol=1e-6)
    assert len(runtime.runs) == len(runtime.batches) >= 2
    assert [item for batch in runtime.batches for item in batch] == texts

    calls = len(runtime.runs)
    assert embedder.encode([]).shape in {(0,), (0, 2)}
    assert embedder.count_tokens(QUERY) == 2
    assert runtime.encodes == [(QUERY, False)]
    assert len(runtime.runs) == calls


@pytest.mark.parametrize("column_logits", [False, True])
def test_reranker_math(tmp_path, runtime, column_logits, batch_size, monkeypatch):
    # Task card 6, Reranker math; M6a backend plan, Approach step 2.
    # Batch update task card, output rows and input order across calls.
    from luatgt.retrieval.rerank import CachedReranker, OnnxReranker

    int8_dir = tmp_path / "int8"
    write_export(int8_dir, RERANK[2])
    runtime.configure_batch(OnnxReranker, batch_size, monkeypatch)
    scorer = OnnxReranker(int8_dir)
    assert scorer.score(QUERY, []) == []
    assert runtime.runs == []

    extra_texts = [f"{TEXTS[0]} ({i})" for i in range(runtime.batch_limit - 1)]
    texts = [TEXTS[0], *extra_texts, TEXTS[1]]
    runtime.token_ids = {(QUERY, text): i for i, text in enumerate(texts)}
    expected = np.linspace(0.75, 0.25, len(texts))
    logits = np.log(expected / (1 - expected)).astype(np.float32)
    runtime.output_rows = logits[:, None] if column_logits else logits
    scores = scorer.score(QUERY, texts)
    assert all(type(score) is float for score in scores)
    assert scores == pytest.approx(expected)
    assert len(runtime.runs) == len(runtime.batches) >= 2
    assert [item for batch in runtime.batches for item in batch] == [
        (QUERY, text) for text in texts
    ]

    cache_path = tmp_path / "scores.json"
    cache = CachedReranker(scorer, cache_path)
    assert cache.score(QUERY, TEXTS) == pytest.approx([0.75, 0.25])
    calls = len(runtime.runs)
    reopened = CachedReranker(OnnxReranker(int8_dir), cache_path)
    assert reopened.score(QUERY, TEXTS[::-1]) == pytest.approx([0.25, 0.75])
    assert len(runtime.runs) == calls

    fp32_dir = tmp_path / "fp32"
    write_export(fp32_dir, RERANK[2], precision="fp32")
    runtime.output_rows = -runtime.output_rows
    other_precision = CachedReranker(OnnxReranker(fp32_dir), cache_path)
    assert other_precision.score(QUERY, TEXTS) == pytest.approx([0.25, 0.75])
    assert len(runtime.runs) > calls
