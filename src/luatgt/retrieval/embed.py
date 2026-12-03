"""Dense embedder (bge-m3 via sentence-transformers, `embed` group) and a
vector cache keyed by model and texts; shared by eval and the API."""

import hashlib
import importlib
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

import numpy as np


class Embedder(Protocol):
    name: str

    def encode(self, texts: Sequence[str]) -> np.ndarray: ...


class BgeM3Embedder:
    MODEL, REVISION = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"

    def __init__(self, max_seq_length: int = 512) -> None:
        # in the cache key and the run record; B1's 512 keeps its old name
        self.name = f"{self.MODEL}@{self.REVISION}" + (
            "" if max_seq_length == 512 else f"#max{max_seq_length}"
        )
        # the `embed` group (torch) is not installed in CI
        st = importlib.import_module("sentence_transformers")
        self._model = st.SentenceTransformer(self.MODEL, revision=self.REVISION)
        self._model.max_seq_length = max_seq_length

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return np.asarray(vectors, dtype=np.float32)

    def count_tokens(self, text: str) -> int:
        return len(self._model.tokenizer.encode(text, add_special_tokens=False))


def encode_cached(
    embedder: Embedder, texts: Sequence[str], cache_dir: Path | None
) -> np.ndarray:
    """Vectors of `texts`, cached under a hash of the model and every text."""
    if cache_dir is None:
        return embedder.encode(texts)
    h = hashlib.sha256()
    for s in [embedder.name, *texts]:
        b = s.encode("utf-8")
        h.update(len(b).to_bytes(8, "big") + b)  # length prefix: no collisions
    path = cache_dir / f"{h.hexdigest()}.npy"
    if path.exists():
        return np.load(path)
    vectors = embedder.encode(texts)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.{uuid.uuid4().hex}.tmp.npy")  # per writer
    np.save(tmp, vectors)
    tmp.replace(path)  # atomic: a killed run never leaves a half-written cache
    return vectors
