"""Acceptance tests for retrieval and verification in M6a step 1."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, cast

import pytest

from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import K_CANDIDATES, Pipeline
from luatgt.generation.verify import verify
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Bm25, Dense, rrf

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

CURRENT = date(2025, 1, 1)
QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"
REWRITE = "Mức phạt xe máy không chấp hành hiệu lệnh của đèn tín hiệu giao thông"


class Search:
    def __init__(self, rankings: dict[str, list[int]]) -> None:
        self.rankings = rankings
        self.queries: list[str] = []

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        self.queries.append(query)
        return [i for i in self.rankings[query] if allowed is None or i in allowed][:k]


class Reranker:
    name = "fixture-reranker"

    def __init__(self) -> None:
        self.queries: list[str] = []

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        self.queries.append(query)
        return [0.9] * len(texts)


def _pipeline(
    dense: Search,
    *,
    bm25: Search | None = None,
    reranker: Reranker | None = None,
    rewrite: str | None = REWRITE,
    count: int = 3,
) -> Pipeline:
    decree = "168/2024/NĐ-CP"
    chunks = [
        Chunk(
            str(i), f"Quy định {i}", decree, (f"{decree}#D7.K{i + 1}",), CURRENT, None
        )
        for i in range(count)
    ]
    understanding = json.dumps({"intent": "rule_question", "rewritten_query": rewrite})
    return Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, dense),
        bm25=cast("Bm25 | None", bm25),
        reranker=reranker,
        understand_chat=None if rewrite is None else FakeChat(lambda _: understanding),
    )


def test_retrieval_defaults_to_question() -> None:
    # M6a backend plan step 1, finding 1; task card A.
    dense = Search({QUESTION: [0], REWRITE: [1]})
    pipeline = _pipeline(dense)

    result = pipeline.answer(QUESTION, CURRENT)

    assert dense.queries == [QUESTION]
    assert result.ranked == (pipeline.chunks[0],)


@pytest.mark.parametrize("hybrid", [False, True], ids=["dense", "hybrid"])
def test_rewritten_retrieval_uses_configured_search(hybrid: bool) -> None:
    # M6a backend plan step 1, finding 1; task card A.
    dense = Search({QUESTION: [0], REWRITE: [1]})
    bm25 = Search({QUESTION: [0], REWRITE: [2]})
    pipeline = replace(
        _pipeline(dense, bm25=bm25 if hybrid else None), retrieve_with="rewritten"
    )

    result = pipeline.answer(QUESTION, CURRENT)

    assert dense.queries == [REWRITE]
    assert bm25.queries == ([REWRITE] if hybrid else [])
    expected = [1, 2] if hybrid else [1]
    assert result.ranked == tuple(pipeline.chunks[i] for i in expected)


@pytest.mark.parametrize("hybrid", [False, True], ids=["dense", "hybrid"])
def test_both_retrieval_fuses_and_caps_candidates(hybrid: bool) -> None:
    # M6a backend plan step 1, finding 1; task card A.
    limit = K_CANDIDATES
    original = list(range(limit))
    rewritten = [limit, limit - 1, *range(limit + 1, 2 * limit - 1)]
    dense = Search({QUESTION: original, REWRITE: rewritten})
    original_keyword = [limit - 2]
    rewritten_keyword = [2 * limit - 2]
    bm25 = Search({QUESTION: original_keyword, REWRITE: rewritten_keyword})
    pipeline = replace(
        _pipeline(dense, bm25=bm25 if hybrid else None, count=2 * limit - 1),
        retrieve_with="both",
    )

    result = pipeline.answer(QUESTION, CURRENT)

    assert sorted(dense.queries) == sorted([QUESTION, REWRITE])
    if hybrid:
        assert sorted(bm25.queries) == sorted([QUESTION, REWRITE])
        original = rrf([original, original_keyword])[:limit]
        rewritten = rrf([rewritten, rewritten_keyword])[:limit]
    expected = rrf([original, rewritten])[:limit]
    assert len(result.ranked) == limit
    assert result.ranked == tuple(pipeline.chunks[i] for i in expected)


@pytest.mark.parametrize("mode", ["question", "rewritten", "both"])
def test_reranker_scores_against_original_question(mode: str) -> None:
    # M6a backend plan step 1, finding 1; task card A.
    dense = Search({QUESTION: [0], REWRITE: [1]})
    reranker = Reranker()
    pipeline = replace(_pipeline(dense, reranker=reranker), retrieve_with=mode)

    pipeline.answer(QUESTION, CURRENT)

    assert set(reranker.queries) == {QUESTION}


@pytest.mark.parametrize("mode", ["rewritten", "both"])
@pytest.mark.parametrize("rewrite", [None, QUESTION], ids=["no-understanding", "same"])
def test_retrieval_falls_back_to_question(mode: str, rewrite: str | None) -> None:
    # M6a backend plan step 1, finding 1; task card A.
    dense = Search({QUESTION: [1, 0]})
    pipeline = replace(_pipeline(dense, rewrite=rewrite), retrieve_with=mode)

    result = pipeline.answer(QUESTION, CURRENT)

    assert set(dense.queries) == {QUESTION}
    assert result.ranked == (pipeline.chunks[1], pipeline.chunks[0])


def test_retrieval_rejects_unknown_mode() -> None:
    # Task card A, invalid retrieve_with.
    pipeline = _pipeline(Search({QUESTION: [0], REWRITE: [1]}))

    with pytest.raises(ValueError):
        replace(pipeline, retrieve_with="unknown").answer(QUESTION, CURRENT)


def test_verification_rejects_substantive_answer_without_citation() -> None:
    # M6a backend plan step 1, finding 2; SPEC §7.2 step 6; US-06 AC2.
    check = verify("Hành vi này bị xử phạt hành chính.", [], set())

    assert not check.ok
    (problem,) = check.problems
    assert "trích dẫn" in problem.casefold()


@pytest.mark.parametrize("answer", [REFUSAL, f"Kết quả tra cứu: {REFUSAL}"])
def test_verification_accepts_refusal_without_citation(answer: str) -> None:
    # Task card B; SPEC §7.3.
    assert verify(answer, [], set()).ok


DECREE = "100/2019/NĐ-CP"
FINE_ID = f"{DECREE}#D47.K5"
SUSPENSION_ID = f"{DECREE}#D6.K10"
FINE = "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng"
SUSPENSION = "Tước giấy phép lái xe từ 01 tháng đến 03 tháng"
FINE_SENTENCE = f"{FINE} theo khoản 5 Điều 47 Nghị định {DECREE}"
SUSPENSION_SENTENCE = f"{SUSPENSION} theo khoản 10 Điều 6 Nghị định {DECREE}"


@pytest.mark.parametrize(
    ("separator", "fine_passage", "suspension_passage"),
    [
        (". ", SUSPENSION, FINE),
        ("! ", "Mức phạt tiền", f"{SUSPENSION}. {FINE}"),
        ("? ", f"{FINE}. {SUSPENSION}", "Hình thức xử phạt bổ sung"),
        ("\n", SUSPENSION, FINE),
    ],
    ids=["period-both", "exclamation-fine", "question-months", "newline-both"],
)
def test_amounts_reject_support_from_another_sentence(
    separator: str, fine_passage: str, suspension_passage: str
) -> None:
    # M6a backend plan step 1, finding 3; SPEC §7.2 step 6; task card C example.
    answer = f"{FINE_SENTENCE}{separator}{SUSPENSION_SENTENCE}."
    context = [
        Passage(fine_passage, DECREE, (FINE_ID,)),
        Passage(suspension_passage, DECREE, (SUSPENSION_ID,)),
    ]

    assert not verify(answer, context, {FINE_ID, SUSPENSION_ID}).ok


def test_amounts_accept_support_from_their_own_sentence() -> None:
    # M6a backend plan step 1, finding 3; SPEC §7.2 step 6; task card C example.
    answer = f"{FINE_SENTENCE}. {SUSPENSION_SENTENCE}."
    context = [
        Passage(FINE, DECREE, (FINE_ID,)),
        Passage(SUSPENSION, DECREE, (SUSPENSION_ID,)),
    ]

    assert verify(answer, context, {FINE_ID, SUSPENSION_ID}).ok


def test_uncited_amount_sentence_falls_back_to_all_answer_citations() -> None:
    # M6a backend plan step 1, finding 3; SPEC §7.2 step 6; task card C fallback.
    answer = f"{FINE_SENTENCE}. {SUSPENSION}. Căn cứ bổ sung [{SUSPENSION_ID}]."
    context = [
        Passage(FINE, DECREE, (FINE_ID,)),
        Passage(SUSPENSION, DECREE, (SUSPENSION_ID,)),
    ]

    assert verify(answer, context, {FINE_ID, SUSPENSION_ID}).ok


@pytest.mark.parametrize(
    ("cited_clause", "record_clause", "record_is_related"),
    [
        ("D7.K7.c", "D7.K7", True),
        ("D7.K7", "D7.K7.c", True),
        ("D7.K7.c", "D7.K4", False),
    ],
    ids=["ancestor", "descendant", "other-sentence"],
)
def test_points_use_violation_records_related_to_own_citation(
    cited_clause: str, record_clause: str, record_is_related: bool
) -> None:
    # M6a backend plan step 1, finding 3; SPEC §7.2 step 6; task card C records.
    decree = "168/2024/NĐ-CP"
    cited_id = f"{decree}#{cited_clause}"
    other_id = f"{decree}#D7.K4"
    record_id = f"{decree}#{record_clause}"
    behavior = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
    context = [
        Passage(behavior, decree, (cited_id,)),
        Passage("Quy định khác", decree, (other_id,)),
    ]
    record = Violation(
        provision_id=record_id,
        document_id=decree,
        vehicle_type="motorbike",
        behavior_text=behavior,
        fine_min=None,
        fine_max=None,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=3,
        other_penalties=(),
        source_ids=(record_id,),
        valid_from=CURRENT,
        valid_to=None,
    )
    answer = f"Trừ 3 điểm giấy phép lái xe theo [{cited_id}]. Xem thêm [{other_id}]."

    check = verify(answer, context, {cited_id, other_id, record_id}, records=[record])

    assert check.ok is record_is_related
