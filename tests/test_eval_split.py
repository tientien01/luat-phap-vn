"""Dev/test split by provision family (plan M3, step 7)."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.schema import Sample, dump_samples
from eval.split import clause_key, families, leaks, split, targets
from eval.validate_dataset import main as validate_main

D100, D168 = "100/2019/NĐ-CP", "168/2024/NĐ-CP"
BASE = Sample(
    id="A001",
    question="?",
    as_of=date(2026, 12, 2),
    gold_provision_ids=(f"{D168}#D6.K4.b",),
    gold_answer="Phạt tiền từ 800.000 đồng đến 1.000.000 đồng.",
    category="A",
    vehicle_type="car",
    split="dev",
    style="legal",
)


def _pool() -> list[Sample]:
    """12 A, 6 C, 3 E samples; A i and C i share a current clause."""
    out = [
        replace(BASE, id=f"A{i:03d}", gold_provision_ids=(f"{D168}#D{i}.K4.b",))
        for i in range(1, 13)
    ]
    out += [
        replace(
            BASE,
            id=f"C{i:03d}",
            category="C",
            gold_provision_ids=(f"{D100}#D{i}.K3.a", f"{D168}#D{i}.K4.c"),
        )
        for i in range(1, 7)
    ]
    out += [
        replace(
            BASE, id=f"E{i:03d}", category="E", gold_provision_ids=(), vehicle_type=None
        )
        for i in range(1, 4)
    ]
    return out


def test_clause_key_drops_the_point_only() -> None:
    assert clause_key(f"{D168}#D6.K4.b") == f"{D168}#D6.K4"
    assert clause_key(f"{D168}#D6.K4") == f"{D168}#D6.K4"
    assert clause_key(f"{D168}#D6") == f"{D168}#D6"


def test_families_link_samples_sharing_a_clause_transitively() -> None:
    pool = _pool()
    by_id = {frozenset(pool[i].id for i in f) for f in families(pool)}
    assert frozenset({"A001", "C001"}) in by_id  # D1.K4.b and D1.K4.c: one clause
    assert frozenset({"A012"}) in by_id
    assert frozenset({"E001"}) in by_id  # no gold: alone


def test_split_meets_targets_without_leaks_and_is_deterministic() -> None:
    pool = _pool()
    seed = next(seed for seed in range(100) if split(pool, seed) is not None)
    out = split(pool, seed)
    assert out is not None and out == split(pool, seed)
    want = targets(pool)
    for group in "ACE":
        n = sum(s.split == "test" and s.category == group for s in out)
        assert abs(n - want[group]) <= 1
    assert leaks(out) == []
    assert [s.id for s in out] == [s.id for s in pool]  # order kept


def test_leaks_names_a_clause_cited_from_both_sides() -> None:
    c = replace(
        BASE,
        id="C001",
        category="C",
        split="test",
        gold_provision_ids=(f"{D100}#D5.K3.a", f"{D168}#D6.K4.c"),
    )
    assert leaks([BASE, c]) == [f"{D168}#D6.K4"]


def test_validator_cli_reports_a_leak(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    c = replace(BASE, id="A002", split="test", gold_provision_ids=(f"{D168}#D6.K4.c",))
    path = tmp_path / "d.jsonl"
    dump_samples([BASE, c], path)
    corpus = Path("tests/fixtures/eval/consolidated")
    validate_main([str(path), "--current", "2026-12-02", "--corpus", str(corpus)])
    assert f"dataset: clause {D168}#D6.K4 in dev and test" in capsys.readouterr().err
