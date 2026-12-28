"""Question parsing, negatives and the teacher's veto (plan M10 step 3)."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from eval.rerank_data import (
    LlmCache,
    Row,
    Source,
    apply_check,
    clean,
    drop_copies,
    parse_questions,
    pick_negatives,
)
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat

DAY = date(2025, 1, 1)


def _record(pid: str, text: str) -> Violation:
    none = (None,) * 5
    return Violation(pid, "168/2024/NĐ-CP", "car", text, *none, (), (pid,), DAY, None)


def _row(*scores: float) -> Row:
    n = len(scores)
    texts = tuple(f"đoạn {i}" for i in range(n))
    ids = tuple((f"168/2024/NĐ-CP#D6.K{i}",) for i in range(n))
    kinds = ("source", *["retrieved"] * (n - 1))
    return Row("lùi xe", "phrase", "car", "2025-01-01", ids[0][0], texts, ids, kinds,
               scores)  # fmt: skip


def test_a_legal_question_as_long_as_the_clause_is_left_out() -> None:
    r = _record("168/2024/NĐ-CP#D6.K4.đ", "Lùi xe trong hầm đường bộ;")
    chunk = Chunk("1", r.behavior_text, r.document_id, (r.provision_id,), DAY, None)
    long = " ".join(["từ"] * 41)
    reply = json.dumps({"legal": [long, "Lùi ô tô trong hầm bị phạt sao?"]})
    assert parse_questions(reply, Source(chunk, r, DAY)) == [
        ("legal", "Lùi ô tô trong hầm bị phạt sao?")
    ]


def test_a_question_that_cites_law_or_an_amount_is_left_out() -> None:
    r = _record("168/2024/NĐ-CP#D6.K4.đ", "Lùi xe trong hầm đường bộ;")
    chunk = Chunk("1", r.behavior_text, r.document_id, (r.provision_id,), DAY, None)
    reply = {
        "legal": "Theo Điều 6, lùi xe ô tô trong hầm bị phạt bao nhiêu?",
        "colloquial": "Lùi ô tô trong hầm có bị phạt 3 triệu không?",
        "phrase": ["lùi xe  trong hầm đường bộ", "lùi xe trong hầm đường bộ"],
    }
    got = parse_questions(f"```json\n{json.dumps(reply)}\n```", Source(chunk, r, DAY))
    assert got == [("phrase", "lùi xe trong hầm đường bộ")]
    assert parse_questions("không phải JSON", Source(chunk, r, DAY)) == []


def test_negatives_are_capped_per_kind_and_never_repeat_a_text() -> None:
    a, b, c, d = (_record(f"168/2024/NĐ-CP#D6.K{i}", f"hành vi {i}") for i in range(4))
    got = pick_negatives([a, d], [a, b, c], [], n=3)
    assert [(x.behavior_text, kind) for x, kind in got] == [
        ("hành vi 0", "neighbor"),
        ("hành vi 1", "neighbor"),
        ("hành vi 3", "retrieved"),
    ]


def test_a_negative_as_good_as_the_source_is_removed() -> None:
    row, why = clean(_row(0.9, 0.95, 0.9, 0.5, 0.4, 0.3))
    assert row is not None and not why
    assert row.logits == (0.9, 0.5, 0.4, 0.3)
    assert row.candidate_ids[1] == ("168/2024/NĐ-CP#D6.K3",)


def test_a_question_whose_source_ranks_below_third_is_dropped() -> None:
    assert clean(_row(0.5, 0.9, 0.8, 0.7, 0.1, 0.1, 0.1)) == (None, "source below 3rd")
    assert clean(_row(0.9, 0.95, 0.4, 0.3)) == (None, "under 3 negatives")


def _checked(reply: object, style: str = "legal") -> tuple[list[Row], dict[str, int]]:
    row = replace(_row(3.0, 2.0, 1.0, 0.0, -1.0), style=style)
    ids = [c[0] for c in row.candidate_ids] + ["168/2024/NĐ-CP#D7.K1"]
    kept, why = apply_check([row], ids, json.dumps(reply))
    return kept, dict(why)


def test_the_check_drops_a_question_that_misses_its_source() -> None:
    for reply in ({"1": [2]}, {"1": []}, {}, "không phải JSON"):
        kept, why = _checked(reply)
        assert kept == [] and why == {"dropped: does not match its source": 1}


def test_one_other_right_passage_leaves_the_negatives_two_drop_the_question() -> None:
    (row,), why = _checked({"1": [1, 3]})
    assert row.logits == (3.0, 2.0, 0.0, -1.0)
    assert why == {"negatives that answer too": 1}
    assert _checked({"1": [1, 2, 3]})[0] == []


def test_a_phrase_ignores_passages_that_are_not_its_candidates() -> None:
    (row,), _ = _checked({"1": [1, 6]}, "phrase")
    assert len(row.candidates) == 5
    (row,), _ = _checked({"1": [1, 2, 6]}, "phrase")
    assert len(row.candidates) == 4


def test_llm_cache_asks_once_and_stops_at_the_cost_cap(tmp_path: Path) -> None:
    calls = []

    def reply(messages: list[dict[str, str]]) -> str:
        calls.append(messages)
        return "xong"

    chat = FakeChat(reply)
    prompts = [[{"role": "user", "content": f"câu {i}"}] for i in range(5)]
    path = tmp_path / "cache.jsonl"
    assert LlmCache(chat, path, 1.0).ask_all(prompts) == ["xong"] * 5
    assert LlmCache(chat, path, 1.0).ask_all(prompts) == ["xong"] * 5
    assert len(calls) == 5
    with pytest.raises(RuntimeError, match="max-cost"):
        LlmCache(chat, tmp_path / "new.jsonl", -1.0).ask(prompts[0])


def test_a_passage_that_holds_a_gold_text_is_dropped() -> None:
    row = _row(5.0, 4.0, 3.0, 2.0, 1.0)
    gold = "Không hướng dẫn hành khách ngồi đúng vị trí;"
    copy = "Phạt tiền đối với hành vi: không hướng dẫn hành khách ngồi đúng vị trí."
    texts = list(row.candidates)
    negative = replace(row, candidates=(*texts[:2], copy, *texts[3:]))
    (kept,), n = drop_copies([negative], {gold})
    assert n == 1 and copy not in kept.candidates
    assert kept.logits == (5.0, 4.0, 2.0, 1.0)
    source = replace(row, candidates=(copy, *texts[1:]))
    assert drop_copies([source], {gold}) == ([], 1)
    assert drop_copies([negative], {"Không hướng dẫn hành khách"}) == ([negative], 0)
