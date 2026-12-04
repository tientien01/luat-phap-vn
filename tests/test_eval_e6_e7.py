"""Acceptance tests for M5 structured lookup, refusal, and verification."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING

import numpy as np

from eval.baselines.e import E
from eval.schema import Sample
from luatgt.generation.citations import REFUSAL
from luatgt.ingest.extract import Violation
from luatgt.llm import FakeChat

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from luatgt.ingest.index import Chunk

D168 = "168/2024/NĐ-CP"
PID = f"{D168}#D7.K4.a"
OTHER_PID = f"{D168}#D7.K4.b"
VALID_FROM = date(2025, 1, 1)
AS_OF = date(2025, 8, 12)
CURRENT = date(2026, 12, 2)
BEHAVIOR = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;"
PENALTY = "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng"
VERIFIED_ANSWER = f"{PENALTY}. [{PID}]"
SAMPLE = Sample(
    "m5-a-01",
    "Ngày 12/08/2025, ô tô vượt đèn đỏ bị phạt bao nhiêu?",
    AS_OF,
    (PID,),
    VERIFIED_ANSWER,
    "A",
    "car",
    "dev",
    "colloquial",
)


class FixedEmbedder:
    name = "fixture-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([(1.0, 0.0) for _ in texts], dtype=np.float32)


class LookupReranker:
    name = "fixture-reranker"

    def __init__(self, scores: dict[str, float]) -> None:
        self.scores = scores

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [self.scores[text] for text in texts]


def _chunk(pid: str, text: str) -> Chunk:
    from luatgt.ingest.index import Chunk

    return Chunk(
        f"{pid}@{VALID_FROM.isoformat()}", text, D168, (pid,), VALID_FROM, None
    )


def _record(
    fine: int,
    *,
    pid: str = PID,
    vehicle_type: str | None = "car",
    valid_from: date = VALID_FROM,
    valid_to: date | None = None,
) -> Violation:
    return Violation(
        provision_id=pid,
        document_id=D168,
        vehicle_type=vehicle_type,
        behavior_text=BEHAVIOR,
        fine_min=fine,
        fine_max=fine,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=None,
        other_penalties=(),
        source_ids=(pid,),
        valid_from=valid_from,
        valid_to=valid_to,
    )


def _understanding(intent: str = "fine_lookup") -> str:
    return json.dumps(
        {
            "intent": intent,
            "vehicle_type": None if intent == "out_of_scope" else "car",
            "rewritten_query": "Ô tô không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
        },
        ensure_ascii=False,
    )


def _chat(*replies: str) -> FakeChat:
    scripted_replies = iter(replies)
    return FakeChat(lambda _: next(scripted_replies))


def _user_messages(messages: list[dict[str, str]]) -> list[str]:
    return [message["content"] for message in messages if message["role"] == "user"]


def _e7(
    chat: FakeChat,
    tmp_path: Path,
    *,
    extra_context_id: str | None = None,
    score: float = 0.9,
    refuse_below: float | None = None,
) -> E:
    chunk = _chunk(PID, f"{PENALTY} đối với hành vi sau: {BEHAVIOR}")
    if extra_context_id is not None:
        chunk = replace(chunk, provision_ids=(PID, extra_context_id))
    return E(
        "E7",
        chat,
        FixedEmbedder(),
        [chunk],
        reranker=LookupReranker({chunk.text: score}),
        cache_dir=tmp_path,
        tokenize=str.split,
        records=[_record(4_000_000)],
        corpus_ids={PID},
        refuse_below=refuse_below,
    )


def test_e6_context_lookup_filters_by_context_and_question_period(
    tmp_path: Path,
) -> None:
    # Task card item 1; M5 plan step 4(a); SPEC §11.3.
    sample = replace(SAMPLE, question="Năm 2025, ô tô vượt đèn đỏ bị phạt bao nhiêu?")
    context = _chunk(PID, BEHAVIOR)
    outside_context = _chunk(OTHER_PID, "Dừng xe, đỗ xe trên cầu;")
    records = [
        _record(4_000_000, valid_from=date(2025, 6, 1), valid_to=date(2026, 1, 1)),
        _record(2_000_000, pid=OTHER_PID),
        _record(1_000_000, valid_from=date(2024, 1, 1), valid_to=VALID_FROM),
    ]
    chat = _chat(VERIFIED_ANSWER)
    config = E(
        "E6",
        chat,
        FixedEmbedder(),
        [context, outside_context],
        reranker=LookupReranker({context.text: 0.9, outside_context.text: 0.8}),
        cache_dir=tmp_path,
        tokenize=str.split,
        k_context=1,
        records=records,
        lookup="context",
    )

    answer = config.answer(sample, CURRENT)

    (generation,) = chat.calls
    prompt = "\n".join(_user_messages(generation))
    assert BEHAVIOR in prompt
    assert "4.000.000 đồng" in prompt
    assert "2.000.000 đồng" not in prompt
    assert "1.000.000 đồng" not in prompt
    assert answer.info["records"] == 1


def test_e6_query_lookup_includes_reported_vehicle_and_untyped_records(
    tmp_path: Path,
) -> None:
    # Task card item 2; SPEC §7.2 steps 1 and 2a; M5 plan step 4(b).
    sample = replace(
        SAMPLE, question="Vượt đèn đỏ bị phạt bao nhiêu?", vehicle_type="motorbike"
    )
    chunk = _chunk(PID, BEHAVIOR)
    chat = _chat(_understanding(), VERIFIED_ANSWER)
    config = E(
        "E6",
        chat,
        FixedEmbedder(),
        [chunk],
        reranker=LookupReranker({chunk.text: 0.9}),
        cache_dir=tmp_path,
        tokenize=str.split,
        records=[
            _record(4_000_000, vehicle_type="car"),
            _record(2_000_000, vehicle_type=None),
            _record(1_000_000, vehicle_type="motorbike"),
        ],
        lookup="query",
    )

    answer = config.answer(sample, CURRENT)

    understanding, generation = chat.calls
    assert _user_messages(understanding) == [sample.question]
    prompt = "\n".join(_user_messages(generation))
    assert "4.000.000 đồng" in prompt
    assert "2.000.000 đồng" in prompt
    assert "1.000.000 đồng" not in prompt
    assert answer.info["records"] == 2


def test_e7_refuses_out_of_scope_before_retrieval(tmp_path: Path) -> None:
    # Task card item 3; US-05 AC1 and AC3; SPEC §7.3.
    sample = replace(SAMPLE, question="Thủ tục ly hôn?", gold_provision_ids=())
    chat = _chat(_understanding("out_of_scope"))

    answer = _e7(chat, tmp_path).answer(sample, CURRENT)

    assert answer.text == REFUSAL
    assert answer.retrieved == ()
    assert answer.info["refusal"] == "out_of_scope"
    (understanding,) = chat.calls
    assert _user_messages(understanding) == [sample.question]


def test_e7_refuses_question_before_earliest_chunk(tmp_path: Path) -> None:
    # Task card item 4; US-02 AC4; SPEC §7.3.
    sample = replace(SAMPLE, question="Năm 2010, ô tô vượt đèn đỏ bị phạt bao nhiêu?")
    chat = _chat(_understanding())

    answer = _e7(chat, tmp_path).answer(sample, CURRENT)

    assert answer.text == REFUSAL
    assert answer.info["refusal"] == "out_of_range"
    (understanding,) = chat.calls
    assert _user_messages(understanding) == [sample.question]


def test_e7_refuses_when_best_rerank_score_is_below_threshold(tmp_path: Path) -> None:
    # Task card item 5; SPEC §7.3; US-05 AC2 and AC3.
    chat = _chat(_understanding())

    answer = _e7(chat, tmp_path, score=0.2, refuse_below=0.5).answer(SAMPLE, CURRENT)

    assert answer.text == REFUSAL
    assert answer.info["refusal"] == "low_score"
    assert answer.info["top_score"] == 0.2
    (understanding,) = chat.calls
    assert _user_messages(understanding) == [SAMPLE.question]


def test_e7_retries_unknown_corpus_citation_with_problem_in_user_message(
    tmp_path: Path,
) -> None:
    # Task card item 6; SPEC §7.2 step 6; M5 plan step 5.
    # Include the citation in context so only the corpus membership check can reject it.
    chat = _chat(_understanding(), f"{PENALTY}. [{OTHER_PID}]", VERIFIED_ANSWER)

    answer = _e7(chat, tmp_path, extra_context_id=OTHER_PID).answer(SAMPLE, CURRENT)

    understanding, _, retry = chat.calls
    assert _user_messages(understanding) == [SAMPLE.question]
    assert retry[-1]["role"] == "user"
    assert OTHER_PID in retry[-1]["content"]
    assert answer.text == VERIFIED_ANSWER
    assert answer.info["confidence"] == "high"
    assert answer.info["retries"] == 1
    assert answer.info["problems"] == []


def test_e7_keeps_second_answer_with_low_confidence_after_both_fail(
    tmp_path: Path,
) -> None:
    # Task card item 7; US-06 AC2; SPEC §7.2 step 6; M5 plan step 5.
    first = f"Mức phạt là 5.000.000 đồng. [{PID}]"
    second = f"Người vi phạm bị phạt 5.000.000 đồng. [{PID}]"
    chat = _chat(_understanding(), first, second)

    answer = _e7(chat, tmp_path).answer(SAMPLE, CURRENT)

    assert len(chat.calls) == 3
    assert answer.text == second
    assert answer.info["confidence"] == "low"
    assert answer.info["retries"] == 1
    assert answer.info["problems"]


def test_e7_does_not_retry_a_verified_first_answer(tmp_path: Path) -> None:
    # Task card item 8; SPEC §7.2 step 6; M5 plan step 5.
    chat = _chat(_understanding(), VERIFIED_ANSWER)

    answer = _e7(chat, tmp_path).answer(SAMPLE, CURRENT)

    understanding, _ = chat.calls
    assert _user_messages(understanding) == [SAMPLE.question]
    assert answer.text == VERIFIED_ANSWER
    assert answer.info["retries"] == 0
    assert answer.info["confidence"] == "high"


def test_e5_keeps_empty_answer_info(tmp_path: Path) -> None:
    # Task card item 9; SPEC §11.3; M5 plan steps 4 and 5.
    chunk = _chunk(PID, BEHAVIOR)
    chat = _chat(VERIFIED_ANSWER)
    config = E(
        "E5",
        chat,
        FixedEmbedder(),
        [chunk],
        reranker=LookupReranker({chunk.text: 0.9}),
        cache_dir=tmp_path,
        tokenize=str.split,
    )

    assert config.answer(SAMPLE, CURRENT).info == {}
