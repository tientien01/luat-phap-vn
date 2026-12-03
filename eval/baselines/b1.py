"""B1: naive RAG — 512-token chunks, dense retrieval only, no temporal filter
(SPEC §11.3)."""

import hashlib
import importlib
import uuid
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import Protocol

import numpy as np

from eval.baselines import Answer, Passage
from eval.baselines.prompt import messages
from eval.schema import Sample
from luatgt.ingest.consolidate import Provision, flatten
from luatgt.ingest.fetch import MANIFEST, load_manifest
from luatgt.ingest.parse import parse
from luatgt.ingest.text import document_lines
from luatgt.llm import ChatModel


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


def render(p: Provision) -> str:
    if p.point is not None:
        return f"{p.point}) {p.text}"
    if p.clause is not None:
        return f"{p.clause}. {p.text}"
    head = f"Điều {p.article}. {p.heading}"
    return f"{head} {p.text}" if p.text else head


def _pack(
    items: Sequence[str], sep: str, fits: Callable[[str], bool]
) -> list[list[str]]:
    """Greedy groups of consecutive items whose `sep`-join fits."""
    groups: list[list[str]] = []
    for item in items:
        if groups and fits(sep.join([*groups[-1], item])):
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


def _split(line: str, fits: Callable[[str], bool]) -> list[str]:
    """Whitespace pieces of an over-long line, each fitting; a word that alone
    does not fit is cut into characters."""
    words: list[str] = []
    for w in line.split():
        words += [w] if fits(w) else ["".join(g) for g in _pack(w, "", fits)]
    return [" ".join(g) for g in _pack(words, " ", fits)]


def chunk_provisions(
    document_id: str,
    provisions: Sequence[Provision],
    count_tokens: Callable[[str], int],
    limit: int = 510,
) -> list[Passage]:
    def fits(text: str) -> bool:
        return count_tokens(text) <= limit

    chunks: list[tuple[list[str], list[str]]] = []  # (lines, provision ids)
    open_chunk = False  # a split long line never shares a chunk
    for p in provisions:
        line = render(p)
        if not fits(line):
            chunks += [([piece], [p.id]) for piece in _split(line, fits)]
            open_chunk = False
        elif open_chunk and fits("\n".join([*chunks[-1][0], line])):
            chunks[-1][0].append(line)
            if p.id not in chunks[-1][1]:
                chunks[-1][1].append(p.id)
        else:
            chunks.append(([line], [p.id]))
            open_chunk = True
    return [Passage("\n".join(lines), document_id, tuple(ids)) for lines, ids in chunks]


def load_passages(
    count_tokens: Callable[[str], int], root: Path = Path()
) -> list[Passage]:
    """Chunks of every manifest document's enacted text (not consolidated)."""
    out: list[Passage] = []
    for doc in load_manifest(root / MANIFEST):
        provisions = flatten(doc.id, parse(document_lines(doc, root)))
        out += chunk_provisions(doc.id, provisions, count_tokens)
    return out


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


class B1:
    name = "B1"

    def __init__(
        self,
        chat: ChatModel,
        embedder: Embedder,
        passages: Sequence[Passage],
        k_context: int = 5,
        k_retrieve: int = 10,
        cache_dir: Path | None = None,
    ) -> None:
        self.chat = chat
        self.embedder = embedder
        self.passages = list(passages)
        self.k_context = k_context
        self.k_retrieve = k_retrieve
        self._vectors = encode_cached(
            embedder, [p.text for p in self.passages], cache_dir
        )

    def retrieve(self, question: str, k: int) -> list[Passage]:
        scores = self._vectors @ self.embedder.encode([question])[0]
        order = np.argsort(-scores, kind="stable")[:k]  # ties by passage order
        return [self.passages[i] for i in order]

    def answer(self, sample: Sample, current: date) -> Answer:
        hits = self.retrieve(sample.question, self.k_retrieve)
        prompt = messages(sample.question, current, hits[: self.k_context])
        return Answer(self.chat.chat(prompt), tuple(hits))
