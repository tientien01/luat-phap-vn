"""Question parsing, negatives and the teacher's veto (plan M10 step 3)."""

import json
from datetime import date

from eval.rerank_data import Row, Source, clean, parse_questions, pick_negatives
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk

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


def test_a_question_that_cites_law_or_an_amount_is_left_out() -> None:
    r = _record("168/2024/NĐ-CP#D6.K4.đ", "Lùi xe trong hầm đường bộ;")
    chunk = Chunk("1", r.behavior_text, r.document_id, (r.provision_id,), DAY, None)
    reply = {
        "legal": "Theo Điều 6, lùi xe ô tô trong hầm bị phạt bao nhiêu?",
        "colloquial": "Lùi ô tô trong hầm có bị phạt 3 triệu không?",
        "phrase": "lùi xe  trong hầm đường bộ",
    }
    got = parse_questions(f"```json\n{json.dumps(reply)}\n```", Source(chunk, r, DAY))
    assert got == {"phrase": "lùi xe trong hầm đường bộ"}
    assert parse_questions("không phải JSON", Source(chunk, r, DAY)) == {}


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
    assert row.scores == (0.9, 0.5, 0.4, 0.3)
    assert row.candidate_ids[1] == ("168/2024/NĐ-CP#D6.K3",)


def test_a_question_whose_source_ranks_below_third_is_dropped() -> None:
    assert clean(_row(0.5, 0.9, 0.8, 0.7, 0.1, 0.1, 0.1)) == (None, "source below 3rd")
    assert clean(_row(0.9, 0.95, 0.4, 0.3)) == (None, "under 3 negatives")
