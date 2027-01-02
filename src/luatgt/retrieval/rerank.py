"""Cross-encoder reranking with a score cache (SPEC §7.2 step 4, plan M4
step 7)."""

import hashlib
import importlib
import json
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import numpy as np

from luatgt.retrieval.embed import load_onnx, run_onnx


class Reranker(Protocol):
    name: str

    def score(self, query: str, texts: Sequence[str]) -> list[float]: ...


class HasText(Protocol):
    @property
    def text(self) -> str: ...


class BgeReranker:
    MODEL, REVISION = (
        "BAAI/bge-reranker-v2-m3",
        "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e",
    )
    MAX_LENGTH = 1024  # query + chunk; E chunks reach ~1,900 tokens (measured)
    name = f"{MODEL}@{REVISION}#max{MAX_LENGTH}"  # in the score cache key

    def __init__(self) -> None:
        # the `embed` group (torch) is not installed in CI
        st = importlib.import_module("sentence_transformers")
        self._model = st.CrossEncoder(
            self.MODEL, revision=self.REVISION, max_length=self.MAX_LENGTH
        )

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        if not texts:
            return []
        scores = self._model.predict([(query, t) for t in texts])
        return [float(s) for s in scores]


class OnnxReranker:
    """bge-reranker-v2-m3 from an ONNX export; sigmoid of the logit, the scale
    CrossEncoder gives one-label models (REFUSE_BELOW relies on it)."""

    BATCH = 1  # int8 scores must not depend on batch-mates (see OnnxEmbedder)

    def __init__(
        self, model_dir: Path, max_length: int = 1024, threads: int | None = None
    ) -> None:
        self._session, self._tok, meta = load_onnx(model_dir, max_length, threads)
        self.name = (
            f"{meta['model']}@{meta['revision']}#max{max_length}"
            f"#onnx-{meta['precision']}"
        )

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        out: list[float] = []
        for i in range(0, len(texts), self.BATCH):
            pairs = [(query, t) for t in texts[i : i + self.BATCH]]
            logits = run_onnx(self._session, self._tok.encode_batch(pairs))
            out += [float(s) for s in 1 / (1 + np.exp(-logits.reshape(len(pairs))))]
        return out


def _key(*parts: str) -> str:
    h = hashlib.sha256()
    for s in parts:
        b = s.encode("utf-8")
        h.update(len(b).to_bytes(8, "big") + b)  # length prefix: no collisions
    return h.hexdigest()


class CachedReranker:
    def __init__(self, inner: Reranker, path: Path) -> None:
        self.inner = inner
        self.name = inner.name
        self.path = path
        self._cache: dict[str, float] = (
            json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        )

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        keys = [_key(self.inner.name, query, t) for t in texts]
        miss = sorted({i for i, k in enumerate(keys) if k not in self._cache})
        if miss:
            new = self.inner.score(query, [texts[i] for i in miss])
            self._cache.update({keys[i]: s for i, s in zip(miss, new, strict=True)})
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(f"{self.path.name}.{uuid.uuid4().hex}.tmp")
            tmp.write_text(json.dumps(self._cache), encoding="utf-8")
            tmp.replace(self.path)  # atomic: a killed run never leaves half a cache
        return [self._cache[k] for k in keys]


def rerank_scored[T: HasText](
    query: str, items: Sequence[T], reranker: Reranker, k: int
) -> list[tuple[T, float]]:
    scores = reranker.score(query, [c.text for c in items])
    order = sorted(range(len(items)), key=lambda i: -scores[i])  # stable on ties
    return [(items[i], scores[i]) for i in order[:k]]


def rerank[T: HasText](
    query: str, items: Sequence[T], reranker: Reranker, k: int
) -> list[T]:
    return [item for item, _ in rerank_scored(query, items, reranker, k)]
