"""Acceptance tests for M6a step 2 API model serving."""

from __future__ import annotations

import builtins
import importlib
from collections.abc import Callable, Sequence
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from test_m6a_step1b import FixedEmbedder, FixedReranker
from test_m6a_step1b_fixes import MOTORBIKE, QUESTION, violation

from eval import validate_dataset
from luatgt import llm
from luatgt.api import main as api
from luatgt.generation.citations import REFUSAL
from luatgt.ingest import extract, index
from luatgt.ingest.index import Chunk
from luatgt.retrieval import embed, expand, rerank


class EmbedderStub(FixedEmbedder):
    def __init__(self) -> None:
        self.encode = Mock(side_effect=super().encode)
        self.count_tokens = Mock(return_value=42)


class ServingModels:
    def __init__(self) -> None:
        self.onnx_embedders: list[tuple[Path, int, EmbedderStub]] = []
        self.onnx_rerankers: list[tuple[Path, int]] = []
        self.corpus_embedders: list[embed.Embedder] = []

    def onnx_embedder(self, model_dir: Path, max_seq_length: int = 512) -> EmbedderStub:
        model = EmbedderStub()
        self.onnx_embedders.append((Path(model_dir), max_seq_length, model))
        return model

    def onnx_reranker(self, model_dir: Path, max_length: int = 1024) -> FixedReranker:
        self.onnx_rerankers.append((Path(model_dir), max_length))
        return FixedReranker()

    def encode_cached(
        self, embedder: embed.Embedder, texts: Sequence[str], cache_dir: Path | None
    ) -> np.ndarray:
        self.corpus_embedders.append(embedder)
        return embedder.encode(texts)

    @staticmethod
    def load_chunks(
        count_tokens: Callable[[str], int], folder: Path | None = None
    ) -> list[Chunk]:
        count_tokens(MOTORBIKE.text)
        return [MOTORBIKE]


@pytest.fixture
def serving_models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ServingModels:
    models = ServingModels()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AZURE_OPENAI_ANSWER_DEPLOYMENT", "unit-test")
    monkeypatch.setenv("AZURE_OPENAI_DRAFT_DEPLOYMENT", "unit-test")
    monkeypatch.setattr(llm, "AzureChat", lambda _: llm.FakeChat(lambda _: REFUSAL))
    monkeypatch.setattr(embed, "BgeM3Embedder", lambda *_: EmbedderStub())
    monkeypatch.setattr(rerank, "BgeReranker", FixedReranker)
    monkeypatch.setattr(embed, "OnnxEmbedder", models.onnx_embedder)
    monkeypatch.setattr(rerank, "OnnxReranker", models.onnx_reranker)
    monkeypatch.setattr(embed, "encode_cached", models.encode_cached)
    monkeypatch.setattr(index, "load_chunks", models.load_chunks)
    monkeypatch.setattr(expand, "load_graph", lambda *args, **kwargs: {})
    monkeypatch.setattr(validate_dataset, "load_corpus", lambda *args, **kwargs: {})
    monkeypatch.setattr(
        extract,
        "load_violations",
        lambda *args, **kwargs: [violation(MOTORBIKE, "motorbike")],
    )
    return models


def test_api_constructs_int8_embedder_and_reranker(
    serving_models: ServingModels,
) -> None:
    # Task card criterion 1, M6a plan step 2 and SPEC §8.1.
    api.build_pipeline()

    assert (
        [(path, limit) for path, limit, _ in serving_models.onnx_embedders],
        serving_models.onnx_rerankers,
    ) == (
        [(Path("models/onnx/bge-m3/int8"), 2048)],
        [  # the fast path's, then the agent's (decision 0007)
            (Path("models/onnx/lupe/int8"), 1024),
            (Path("models/onnx/bge-reranker-v2-m3/int8"), 1024),
        ],
    )


@pytest.mark.usefixtures("serving_models")
def test_api_avoids_torch_models_and_sentence_transformers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Task card criterion 2, M6a plan step 2 and SPEC §8.1.
    for module, name in ((embed, "BgeM3Embedder"), (rerank, "BgeReranker")):
        monkeypatch.setattr(
            module, name, Mock(side_effect=AssertionError(f"{name} constructed"))
        )

    original_import = builtins.__import__
    original_import_module = importlib.import_module

    def check_import(name: str) -> None:
        assert name.split(".", 1)[0] != "sentence_transformers", f"API imported {name}"

    def guarded_import(name: str, *args, **kwargs):
        check_import(name)
        return original_import(name, *args, **kwargs)

    def guarded_import_module(name: str, package: str | None = None):
        check_import(name)
        return original_import_module(name, package)

    with monkeypatch.context() as imports:
        imports.setattr(builtins, "__import__", guarded_import)
        imports.setattr(importlib, "import_module", guarded_import_module)
        api.build_pipeline()


def test_api_shares_onnx_embedder_for_corpus_queries_and_tokens(
    serving_models: ServingModels,
) -> None:
    # Task card criterion 3 and SPEC §8.1 embedding consistency.
    pipeline = api.build_pipeline()

    assert serving_models.onnx_embedders, "API did not construct an ONNX embedder"
    ((_, _, onnx_embedder),) = serving_models.onnx_embedders
    (corpus_embedder,) = serving_models.corpus_embedders
    assert corpus_embedder is onnx_embedder
    onnx_embedder.count_tokens.assert_called_once_with(MOTORBIKE.text)

    onnx_embedder.encode.reset_mock()
    assert pipeline.dense.search(QUESTION, k=1) == [0]
    onnx_embedder.encode.assert_called_once_with([QUESTION])


@pytest.mark.usefixtures("serving_models")
def test_api_preserves_e9_pipeline_defaults() -> None:
    # Task card criterion 4 and M6a plan step 1b E9 defaults.
    pipeline = api.build_pipeline()

    assert pipeline.vehicle_filter is True
    assert pipeline.retrieve_with == "both"
    assert pipeline.refuse_below == 0.9  # lupe's scale (decision 0007)
    assert pipeline.for_agent.refuse_below == 0.5  # bge's
