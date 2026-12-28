"""Acceptance tests for the leakage guard of the M10 training data
(`eval/rerank_data.py`).

Source: docs/plans/active/m10-small-reranker.md "Step 3. Training data" (leakage
guard) and docs/product/evaluation.md 11.4; a provision family is that of
`eval.split.clause_key`, "the same act" that of
`luatgt.generation.favorable.same_act` at `generate.SAME_ACT`. No models, no network.
"""

import unicodedata
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from eval.schema import Sample, load_samples
from luatgt.ingest.extract import Violation

DOC = "168/2024/NĐ-CP"
OLD = "100/2019/NĐ-CP"
DATASET = Path(__file__).parents[1] / "eval/data/luatgt-temporalqa-v3.jsonl"
RED = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
RED_OLD = "Không chấp hành hiệu lệnh, chỉ dẫn của đèn tín hiệu giao thông"
HELMET = "Không đội mũ bảo hiểm cho người đi mô tô, xe máy"
QUESTION = "Người điều khiển xe mô tô không đội mũ bảo hiểm bị phạt bao nhiêu tiền?"


def _guard(
    samples: Sequence[Sample],
    records: Sequence[Violation] = (),
    dev_rule: str | None = None,
) -> Any:
    from eval.rerank_data import make_guard

    if dev_rule is None:  # the default rule
        return make_guard(samples, records)
    return make_guard(samples, records, dev_rule=dev_rule)


def _too_close(question: str, benchmark: Sequence[str]) -> bool:
    from eval.rerank_data import too_close

    return too_close(question, benchmark)


def _sample(split: str, *gold: str) -> Sample:
    return Sample(
        id=f"{split}-{'-'.join(gold)}",
        question=QUESTION,
        as_of=date(2026, 12, 2),
        gold_provision_ids=gold,
        gold_answer="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng.",
        category="A",
        vehicle_type="motorbike",
        split=split,
        style="legal",
    )


def _record(pid: str, behavior: str, vehicle: str = "motorbike") -> Violation:
    old = pid.startswith(OLD)
    return Violation(
        provision_id=pid,
        document_id=pid.partition("#")[0],
        vehicle_type=vehicle,
        behavior_text=behavior,
        fine_min=800_000,
        fine_max=1_000_000,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=None,
        other_penalties=(),
        source_ids=(pid,),
        valid_from=date(2020, 1, 1) if old else date(2025, 1, 1),
        valid_to=date(2025, 1, 1) if old else None,
    )


# criterion 1 (plan Step 3; split.clause_key): test gold blocks its whole clause
@pytest.mark.parametrize("dev_rule", ["clause", "point", "none"])
def test_test_gold_refuses_its_whole_clause_and_containers(dev_rule: str) -> None:
    guard = _guard([_sample("test", f"{DOC}#D7.K7.c")], dev_rule=dev_rule)
    for unit in ("D7.K7.c", "D7.K7.a", "D7.K7", "D7"):
        assert not guard.allows([f"{DOC}#{unit}"]), unit
    for pid in (f"{DOC}#D7.K6.c", f"{DOC}#D6.K7.c", f"{OLD}#D7.K7.c"):
        assert guard.allows([pid]), pid


# criterion 1 (plan Step 3): a whole-Article gold id refuses everything under it
def test_test_article_gold_refuses_everything_under_it() -> None:
    guard = _guard([_sample("test", f"{DOC}#D8")])
    for unit in ("D8", "D8.K1", "D8.K3.b"):
        assert not guard.allows([f"{DOC}#{unit}"]), unit
    assert guard.allows([f"{DOC}#D80.K1.a"])
    assert guard.allows([f"{DOC}#D9.K1.a"])


# criterion 2 (plan Step 3): dev_rule "clause" treats dev gold like test gold
def test_dev_clause_rule_refuses_the_whole_clause() -> None:
    guard = _guard([_sample("dev", f"{DOC}#D7.K7.c")], dev_rule="clause")
    for unit in ("D7.K7.c", "D7.K7.a", "D7.K7", "D7"):
        assert not guard.allows([f"{DOC}#{unit}"]), unit
    assert guard.allows([f"{DOC}#D7.K6.c"])


# criterion 2 (plan Step 3): "point" (the default) allows sibling points
@pytest.mark.parametrize("dev_rule", [None, "point"])
def test_dev_point_rule_allows_sibling_points(dev_rule: str | None) -> None:
    samples = [_sample("dev", f"{DOC}#D7.K7.c", f"{DOC}#D6.K4")]
    guard = _guard(samples, dev_rule=dev_rule)
    for unit in ("D7.K7.c", "D7.K7", "D7", "D6.K4", "D6.K4.a", "D6"):
        assert not guard.allows([f"{DOC}#{unit}"]), unit
    assert guard.allows([f"{DOC}#D7.K7.a"])
    assert guard.allows([f"{DOC}#D7.K7.b"])


# criterion 2 (plan Step 3): "none" lets dev gold through
def test_dev_none_rule_does_not_block_dev_gold() -> None:
    guard = _guard([_sample("dev", f"{DOC}#D7.K7.c")], dev_rule="none")
    for unit in ("D7.K7.c", "D7.K7", "D7"):
        assert guard.allows([f"{DOC}#{unit}"]), unit


# criterion 2 (interface contract): an unknown dev_rule is an error
def test_unknown_dev_rule_raises() -> None:
    from eval.rerank_data import make_guard

    with pytest.raises(ValueError):
        make_guard([_sample("dev", f"{DOC}#D7.K7.c")], [], dev_rule="article")


# criterion 3 (generate.SAME_ACT): the older decree's version of a test gold act
def test_same_act_of_test_gold_is_refused_for_the_same_vehicle() -> None:
    records = [
        _record(f"{DOC}#D7.K7.c", RED),
        _record(f"{OLD}#D6.K4.e", RED_OLD),
        _record(f"{OLD}#D5.K5.a", RED_OLD, "car"),
        _record(f"{OLD}#D6.K3.i", HELMET),
    ]
    guard = _guard([_sample("test", f"{DOC}#D7.K7.c")], records)
    assert not guard.allows([f"{OLD}#D6.K4.e"])
    assert guard.allows([f"{OLD}#D5.K5.a"])
    assert guard.allows([f"{OLD}#D6.K3.i"])


# criterion 3 (plan Step 3): for dev the same act is blocked unless rule "none"
@pytest.mark.parametrize(
    ("dev_rule", "allowed"), [("clause", False), ("point", False), ("none", True)]
)
def test_same_act_of_dev_gold_follows_dev_rule(dev_rule: str, allowed: bool) -> None:
    records = [_record(f"{DOC}#D7.K7.c", RED), _record(f"{OLD}#D6.K4.e", RED_OLD)]
    guard = _guard([_sample("dev", f"{DOC}#D7.K7.c")], records, dev_rule)
    assert guard.allows([f"{OLD}#D6.K4.e"]) is allowed


# criterion 4 (interface contract): one refused id refuses the passage
def test_one_refused_id_refuses_the_passage() -> None:
    guard = _guard([_sample("test", f"{DOC}#D7.K7.c")])
    free = [f"{DOC}#D7.K6.a", f"{DOC}#D7.K6.b"]
    assert guard.allows(free)
    assert not guard.allows([*free, f"{DOC}#D7.K7.a"])


# criterion 4 (interface contract): ids match by unit, not by string prefix
def test_clause_1_does_not_block_clause_10_or_article_60() -> None:
    guard = _guard([_sample("test", f"{DOC}#D6.K1")])
    assert not guard.allows([f"{DOC}#D6.K1.a"])
    assert guard.allows([f"{DOC}#D6.K10"])
    assert guard.allows([f"{DOC}#D6.K10.a"])
    assert guard.allows([f"{DOC}#D60"])
    assert guard.allows([f"{DOC}#D60.K1"])


# criterion 5 (plan Step 3): the same question in another surface form
@pytest.mark.parametrize(
    "question",
    [
        QUESTION,
        QUESTION.upper(),
        QUESTION.replace("?", " ?!").replace("mô tô ", "mô tô, "),
        "  " + QUESTION.replace(" ", "  ") + "\n",
        unicodedata.normalize("NFD", QUESTION),
        unicodedata.normalize("NFC", QUESTION),
    ],
    ids=["identical", "case", "punctuation", "spacing", "nfd", "nfc"],
)
def test_too_close_ignores_surface_differences(question: str) -> None:
    other = "Ô tô đỗ trên cầu thì xử phạt thế nào?"
    assert _too_close(question, [other, QUESTION])
    assert _too_close(QUESTION, [other, question])


# criterion 5 (plan Step 3): a small wording change is still too close
def test_too_close_catches_a_small_wording_change() -> None:
    changed = QUESTION.replace("bị phạt", "thì bị phạt")
    assert _too_close(changed, [QUESTION])


# criterion 5 (plan Step 3): a question about a different act is kept
def test_too_close_keeps_a_different_act() -> None:
    other = "Ô tô đỗ trên cầu thì xử phạt thế nào?"
    assert not _too_close(other, [QUESTION])
    assert not _too_close(other, [])


# criterion 6 (plan Step 3): no dev or test gold of benchmark v3 can be a source
def test_every_benchmark_gold_id_is_refused_by_default() -> None:
    samples = load_samples(DATASET)
    guard = _guard(samples)
    for split in ("test", "dev"):
        gold = {p for s in samples if s.split == split for p in s.gold_provision_ids}
        assert gold, split
        assert [p for p in sorted(gold) if guard.allows([p])] == [], split
