"""Acceptance tests for the M3 step 8 baseline interfaces."""

import re
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pytest

# isort: split
from eval.baselines.b0 import B0
from eval.baselines.b1 import B1, chunk_provisions, render
from eval.baselines.prompt import PROMPT_VERSION, SYSTEM, messages

# isort: split
from eval.baselines import Answer, Passage
from eval.metrics.answer import REFUSAL
from eval.schema import Sample, load_samples

# isort: split
from luatgt.ingest.consolidate import Provision
from luatgt.llm import FakeChat

CURRENT = date(2026, 12, 2)
D100 = "100/2019/NĐ-CP"
D168 = "168/2024/NĐ-CP"
BRIDGE = Passage("d) Dừng xe, đỗ xe trên cầu;", D100, (f"{D100}#D6.K3.d",))
PAST = Passage(
    "g) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông "
    "hoặc người kiểm soát giao thông;",
    D100,
    (f"{D100}#D6.K4.g",),
)
PRESENT = Passage(
    "d) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông "
    "hoặc người kiểm soát giao thông;",
    D168,
    (f"{D168}#D7.K7.d",),
)


class CountingEmbedder:
    def __init__(self, vectors: dict[str, tuple[float, float]]) -> None:
        self.name = "counting-embedder"
        self.vectors = vectors
        self.calls: list[tuple[str, ...]] = []

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        self.calls.append(tuple(texts))
        return np.array([self.vectors[text] for text in texts], dtype=np.float32)


@pytest.fixture
def historical_sample() -> Sample:
    dataset = Path(__file__).parent / "fixtures" / "eval" / "questions.jsonl"
    return next(sample for sample in load_samples(dataset) if sample.category == "B")


def test_prompt_version_citation_and_refusal_instructions() -> None:
    # M3 Interfaces (step 8), prompt.py, lines 413–417.
    assert PROMPT_VERSION == "answer-v1"
    system = SYSTEM.casefold()
    assert all(word in system for word in ("giao thông", "điểm", "khoản", "điều"))
    assert "nghị định" in system and "luật" in system
    assert REFUSAL in SYSTEM


@pytest.mark.parametrize("passages", [(), (PRESENT, BRIDGE)], ids=["closed", "context"])
def test_messages_puts_current_date_context_and_question_in_order(
    historical_sample: Sample, passages: tuple[Passage, ...]
) -> None:
    # M3 Interfaces (step 8), prompt.py, lines 418–422.
    question = historical_sample.question
    prompt = (
        messages(question, CURRENT, passages)
        if passages
        else messages(question, CURRENT)
    )
    system, user = prompt
    assert system == {"role": "system", "content": SYSTEM}
    assert user["role"] == "user"
    content = user["content"]
    date_line = "Hôm nay là ngày 02/12/2026."
    assert content.startswith(date_line)
    assert content.rstrip().endswith(question)
    if passages:
        first = f"[1] ({PRESENT.document_id})\n{PRESENT.text}"
        second = f"[2] ({BRIDGE.document_id})\n{BRIDGE.text}"
        assert (
            0 < content.index(first) < content.index(second) < content.rindex(question)
        )
    else:
        assert "[1]" not in content


def test_b0_calls_shared_prompt_once_with_no_retrieval(
    historical_sample: Sample,
) -> None:
    # SPEC §11.3 (B0); M3 Interfaces (step 8), b0.py, lines 424–426.
    chat = FakeChat(lambda _: historical_sample.gold_answer)
    baseline = B0(chat)
    assert baseline.name == "B0"
    assert baseline.answer(historical_sample, CURRENT) == Answer(
        historical_sample.gold_answer, ()
    )
    assert chat.calls == [messages(historical_sample.question, CURRENT)]


@pytest.mark.parametrize(
    ("clause", "point", "heading", "text", "expected"),
    [
        (None, None, "Hiệu lực thi hành", "", "Điều 6. Hiệu lực thi hành"),
        (
            None,
            None,
            "Hiệu lực thi hành",
            "Văn bản này.",
            "Điều 6. Hiệu lực thi hành Văn bản này.",
        ),
        ("3", None, "", "Phạt tiền từ 400.000 đồng.", "3. Phạt tiền từ 400.000 đồng."),
        ("3", "d", "", "Dừng xe, đỗ xe trên cầu;", BRIDGE.text),
    ],
)
def test_render_formats_article_clause_and_point(
    clause: str | None, point: str | None, heading: str, text: str, expected: str
) -> None:
    # M3 Interfaces (step 8), b1.py, lines 436–437.
    assert (
        render(Provision("fixture", D100, "6", clause, point, None, heading, text))
        == expected
    )


def test_chunk_provisions_packs_lines_greedily_and_keeps_unique_ids_in_order() -> None:
    # M3 Interfaces (step 8), Passage and b1.py, lines 403–406, 438–444.
    bridge = Provision(
        BRIDGE.provision_ids[0], D100, "6", "3", "d", None, "", BRIDGE.text[3:]
    )
    second = replace(bridge, id=f"{D100}#D6.K3.g", point="g", text="Không báo hiệu;")
    repeated = replace(bridge, text="Dừng xe;")
    last = replace(bridge, id=f"{D100}#D6.K3.a", point="a", text="Lùi.")
    chunks = chunk_provisions(
        D100,
        [bridge, second, repeated, last],
        lambda text: len(text.split()) + text.count("\n"),
        limit=16,
    )
    assert chunks == [
        Passage(
            f"{BRIDGE.text}\ng) Không báo hiệu;\nd) Dừng xe;",
            D100,
            (bridge.id, second.id),
        ),
        Passage("a) Lùi.", D100, (last.id,)),
    ]


@pytest.mark.parametrize(("limit", "word_count"), [(4, 10), (None, 511)])
def test_chunk_provisions_splits_oversize_lines_without_mixing_neighbors(
    limit: int | None, word_count: int
) -> None:
    # SPEC §11.3 (512 tokens); M3 Interfaces (step 8), b1.py, lines 438–444.
    before = Provision(f"{D100}#D6.K3.a", D100, "6", "3", "a", None, "", "Dừng.")
    long = replace(
        before,
        id=f"{D100}#D6.K3.d",
        point="d",
        text=" ".join(f"xe{i}" for i in range(word_count)),
    )
    after = replace(before, id=f"{D100}#D6.K3.g", point="g", text="Lùi.")

    def count_tokens(text: str) -> int:
        return len(text.split())

    provisions = [before, long, after]
    chunks = (
        chunk_provisions(D100, provisions, count_tokens)
        if limit is None
        else chunk_provisions(D100, provisions, count_tokens, limit=limit)
    )
    assert chunks[0] == Passage("a) Dừng.", D100, (before.id,))
    assert chunks[-1] == Passage("g) Lùi.", D100, (after.id,))
    pieces = chunks[1:-1]
    assert len(pieces) > 1
    assert all(p.document_id == D100 and p.provision_ids == (long.id,) for p in pieces)
    assert all(0 < count_tokens(p.text) <= (limit or 510) for p in pieces)
    assert " ".join(p.text for p in pieces).split() == ["d)", *long.text.split()]


def test_b1_retrieve_orders_by_cosine_and_breaks_ties_by_passage_order(
    historical_sample: Sample,
) -> None:
    # M3 Interfaces (step 8), B1.retrieve, lines 454–455.
    question = historical_sample.question
    embedder = CountingEmbedder(
        {
            BRIDGE.text: (0, 1),
            PRESENT.text: (0.6, 0.8),
            PAST.text: (0.6, -0.8),
            question: (1, 0),
        }
    )
    baseline = B1(FakeChat(lambda _: ""), embedder, [BRIDGE, PRESENT, PAST])
    assert baseline.retrieve(question, 2) == [PRESENT, PAST]


@pytest.mark.parametrize(("k_context", "k_retrieve"), [(5, 10), (2, 4)])
def test_b1_sends_only_context_cutoff_but_returns_full_retrieval(
    historical_sample: Sample, k_context: int, k_retrieve: int
) -> None:
    # SPEC §11.3 (B1); M3 Interfaces (step 8), B1.answer, lines 449–456.
    passages = [PRESENT, PAST, BRIDGE] + [
        replace(BRIDGE, text=f"{BRIDGE.text} Đoạn {i}.") for i in range(9)
    ]
    question = historical_sample.question
    # Tie passage scores so the first result is from a document newer than as_of.
    embedder = CountingEmbedder(
        dict.fromkeys([question, *(p.text for p in passages)], (1, 0))
    )
    chat = FakeChat(lambda _: historical_sample.gold_answer)
    baseline = (
        B1(chat, embedder, passages)
        if (k_context, k_retrieve) == (5, 10)
        else B1(chat, embedder, passages, k_context=k_context, k_retrieve=k_retrieve)
    )
    assert baseline.name == "B1"
    assert baseline.answer(historical_sample, CURRENT) == Answer(
        historical_sample.gold_answer, tuple(passages[:k_retrieve])
    )
    assert chat.calls == [messages(question, CURRENT, passages[:k_context])]


def test_b1_reuses_cached_passage_embeddings_across_instances(
    historical_sample: Sample, tmp_path: Path
) -> None:
    # M3 Interfaces (step 8), B1 cache, lines 451–453; decisions dated 2026-12-02.
    question = historical_sample.question
    vectors = {question: (1, 0), BRIDGE.text: (1, 0), PRESENT.text: (0, 1)}
    passages = [BRIDGE, PRESENT]
    chat = FakeChat(lambda _: "")
    first = CountingEmbedder(vectors)
    baseline = B1(chat, first, passages, cache_dir=tmp_path)
    assert baseline.retrieve(question, 2) == passages
    assert baseline.retrieve(question, 1) == [BRIDGE]
    index_inputs = [text for batch in first.calls for text in batch if text != question]
    assert sorted(index_inputs) == sorted(vectors.keys() - {question})

    (cache_file,) = tmp_path.glob("*.npy")
    assert re.fullmatch(r"[0-9a-f]{64}\.npy", cache_file.name)
    assert np.load(cache_file, allow_pickle=False).shape == (2, 2)
    second = CountingEmbedder({question: (1, 0)})
    reloaded = B1(chat, second, passages, cache_dir=tmp_path)
    assert reloaded.retrieve(question, 2) == passages
    assert second.calls == [(question,)]
    assert list(tmp_path.glob("*.npy")) == [cache_file]


@pytest.mark.parametrize("change", ["embedder name", "passage text"])
def test_b1_cache_key_tracks_the_embedder_name_and_passage_text(
    historical_sample: Sample, tmp_path: Path, change: str
) -> None:
    # M3 Interfaces (step 8), B1 cache key, lines 451–453.
    question = historical_sample.question
    chat = FakeChat(lambda _: "")
    first = CountingEmbedder({question: (1, 0), BRIDGE.text: (1, 0)})
    assert B1(chat, first, [BRIDGE], cache_dir=tmp_path).retrieve(question, 1) == [
        BRIDGE
    ]

    passage = (
        replace(BRIDGE, text=BRIDGE.text + " Phạt tiền.")
        if change == "passage text"
        else BRIDGE
    )
    second = CountingEmbedder({question: (1, 0), passage.text: (0, 1)})
    if change == "embedder name":
        second.name = "updated-embedder"
    assert B1(chat, second, [passage], cache_dir=tmp_path).retrieve(question, 1) == [
        passage
    ]
    assert any(passage.text in batch for batch in second.calls)
    assert len(list(tmp_path.glob("*.npy"))) == 2


def test_b1_cache_distinguishes_passage_texts_with_embedded_nuls(
    historical_sample: Sample, tmp_path: Path
) -> None:
    # review finding: 4daadeb, plan lines 291–292 and 462–466.
    question = historical_sample.question
    first = [replace(BRIDGE, text="a\0b"), replace(PRESENT, text="c")]
    second = [replace(BRIDGE, text="a"), replace(PRESENT, text="b\0c")]
    embedder = CountingEmbedder(
        dict.fromkeys([question, *(passage.text for passage in first + second)], (1, 0))
    )
    chat = FakeChat(lambda _: "")
    B1(chat, embedder, first, cache_dir=tmp_path).retrieve(question, 2)
    embedder.calls.clear()

    B1(chat, embedder, second, cache_dir=tmp_path).retrieve(question, 2)

    encoded = {text for batch in embedder.calls for text in batch}
    assert {passage.text for passage in second} <= encoded
    assert len(list(tmp_path.glob("*.npy"))) == 2


def test_b1_cache_build_leaves_only_the_final_npy_file(
    historical_sample: Sample, tmp_path: Path
) -> None:
    # review finding: 4daadeb, plan lines 291–292 and 462–466.
    question = historical_sample.question
    embedder = CountingEmbedder({question: (1, 0), BRIDGE.text: (1, 0)})
    baseline = B1(FakeChat(lambda _: ""), embedder, [BRIDGE], cache_dir=tmp_path)
    baseline.retrieve(question, 1)

    (cache_file,) = tmp_path.iterdir()
    assert cache_file.is_file()
    assert cache_file.suffix == ".npy"
