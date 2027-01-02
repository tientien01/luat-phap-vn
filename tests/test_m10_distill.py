"""Pure parts of the distillation script (plan M10 step 4)."""

import importlib.util
from pathlib import Path
from typing import Any

import pytest

from eval.split import clause_key

SCRIPT = Path(__file__).parents[1] / "models" / "distill_reranker.py"
spec = importlib.util.spec_from_file_location("distill_reranker", SCRIPT)
assert spec and spec.loader
distill: Any = importlib.util.module_from_spec(spec)
spec.loader.exec_module(distill)


def _row(n: int) -> dict[str, Any]:
    return {"query": "lùi xe", "candidates": [f"đoạn {i}" for i in range(n)]}


def test_a_family_is_a_clause_and_never_straddles_the_held_out_split() -> None:
    ids = [f"168/2024/NĐ-CP#D{a}.K{k}.{p}" for a in range(5, 40) for k in range(1, 9)
           for p in "abcd"]  # fmt: skip
    assert all(distill.family(i) == clause_key(i) for i in ids)
    sides: dict[str, set[bool]] = {}
    for i in ids:
        sides.setdefault(clause_key(i), set()).add(distill.held_out(i))
    assert all(len(s) == 1 for s in sides.values())
    share = sum(s == {True} for s in sides.values()) / len(sides)
    assert 0.05 < share < 0.17


@pytest.mark.parametrize("n", [2, 4, 5, 7, 9])
def test_examples_keep_each_label_beside_its_passage(n: int) -> None:
    row, logits = _row(n), [10.0 - i for i in range(n)]
    got = distill.examples([row], [logits], seed=0)
    seen = set()
    for e in got:
        assert e["positive"] == "đoạn 0"
        assert e["label"][0] == 10.0
        assert len(e["label"]) == distill.NEGATIVES + 1
        for k in range(1, distill.NEGATIVES + 1):
            i = int(e[f"negative_{k}"].split()[1])
            assert i > 0 and e["label"][k] == logits[i]
            seen.add(i)
    assert seen == set(range(1, n))


def test_the_teacher_vetoes_a_source_it_ranks_fourth() -> None:
    assert distill.usable([1.0, 2.0, 3.0, 0.0])
    assert not distill.usable([1.0, 2.0, 3.0, 1.0])


def test_agreement_compares_order_not_scale() -> None:
    teacher = [[3.0, 1.0, 0.0], [5.0, 4.0, 1.0]]
    same = [[0.3, 0.1, 0.0], [50.0, 40.0, 10.0]]
    assert distill.agreement(teacher, same) == {"same_top": 1.0, "pair_order": 1.0}
    swapped = [[0.3, 0.1, 0.0], [4.0, 5.0, 1.0]]
    got = distill.agreement(teacher, swapped)
    assert got == {"same_top": 0.5, "pair_order": pytest.approx(5 / 6)}
