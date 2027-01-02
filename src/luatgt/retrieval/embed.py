"""Dense embedder (bge-m3 via sentence-transformers, `embed` group) and a
vector cache keyed by model and texts; shared by eval and the API."""

import hashlib
import importlib
import json
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

import numpy as np

# the API's embedder (plan M6a step 2); the DB loader embeds with the same one
SERVING_DIR = Path("models/onnx/bge-m3/int8")
SERVING_MAX = 2048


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


XLMR_PAD_ID = 1  # both bge models are XLM-RoBERTa: "<pad>" is id 1


def load_onnx(
    model_dir: Path, max_length: int, threads: int | None = None
) -> tuple[Any, Any, dict[str, str]]:
    """Session, truncating+padding tokenizer and export.json of an ONNX export
    (`models/export_onnx.py`); no torch (§8.1). `threads` caps the session's CPU
    threads; None keeps the runtime's default."""
    paths = [model_dir / f for f in ("model.onnx", "tokenizer.json", "export.json")]
    for p in paths:
        if not p.exists():
            raise FileNotFoundError(f"ONNX export file missing: {p}")
    ort = importlib.import_module("onnxruntime")
    options: dict[str, Any] = {}
    if threads is not None:
        options["sess_options"] = ort.SessionOptions()
        options["sess_options"].intra_op_num_threads = threads
    session = ort.InferenceSession(
        str(paths[0]), providers=["CPUExecutionProvider"], **options
    )
    tok = importlib.import_module("tokenizers").Tokenizer.from_file(str(paths[1]))
    tok.enable_truncation(max_length=max_length)
    tok.enable_padding(pad_id=XLMR_PAD_ID, pad_token="<pad>")
    meta = json.loads(paths[2].read_text(encoding="utf-8"))
    return session, tok, meta


def run_onnx(session: Any, encodings: Sequence[Any]) -> np.ndarray:
    """First output of `session` on tokenizer `encodings` (the inputs it declares)."""
    ids = np.array([e.ids for e in encodings], dtype=np.int64)
    arrays = {
        "input_ids": ids,
        "attention_mask": np.array(
            [e.attention_mask for e in encodings], dtype=np.int64
        ),
        "token_type_ids": np.zeros_like(ids),
    }
    feeds = {i.name: arrays[i.name] for i in session.get_inputs()}
    return np.asarray(session.run(None, feeds)[0])


class OnnxEmbedder:
    """bge-m3 dense vectors from an ONNX export: CLS token, L2-normalized,
    as sentence-transformers' bge-m3 pipeline does."""

    # int8 (dynamic) scales activations per batch, so padding from batch-mates
    # moved a vector by up to 0.027; alone it is order-free and was faster
    # (160 chunks: 39.6 s vs 51.1 s at 16, measured)
    BATCH = 1

    def __init__(self, model_dir: Path, max_seq_length: int = 512) -> None:
        self._session, self._tok, meta = load_onnx(model_dir, max_seq_length)
        self._max = max_seq_length
        self.name = (
            f"{meta['model']}@{meta['revision']}"
            + ("" if max_seq_length == 512 else f"#max{max_seq_length}")
            + f"#onnx-{meta['precision']}"
        )

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        parts = []
        for i in range(0, len(texts), self.BATCH):
            batch = self._tok.encode_batch(list(texts[i : i + self.BATCH]))
            cls = run_onnx(self._session, batch)[:, 0]
            parts.append(cls / np.linalg.norm(cls, axis=1, keepdims=True))
        if not parts:
            return np.zeros((0,), dtype=np.float32)
        return np.concatenate(parts).astype(np.float32)

    def count_tokens(self, text: str) -> int:
        # the tokenizer truncates at max_seq_length, so a count there may be
        # larger in truth: fail loudly rather than under-count for chunking
        n = len(self._tok.encode(text, add_special_tokens=False).ids)
        if n >= self._max:
            raise ValueError(f"token count capped at {self._max}; text is longer")
        return n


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
