"""M9a step 1: schema of group F (contract section 2, eval/schema.py).

Sources: docs/product/evaluation.md section 11.6 (sample fields, gold_rows,
gold_total), docs/product/user-stories.md US-10, the F contract section 2.
"""

import dataclasses
import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

# isort: split
from eval.gold_total import GoldRow, GoldTotal, compute_total, gold_answer

from eval.schema import GROUPS, DatasetError, Sample, dump_samples, load_samples

D168 = "168/2024/NĐ-CP"
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "eval" / "data"

R1 = GoldRow(f"{D168}#D7.K4.a", 4_000_000, 6_000_000, 4, None, None)
R2 = GoldRow(f"{D168}#D6.K3.a", 800_000, 1_000_000, 2, None, None)
R3 = GoldRow(f"{D168}#D6.K4.c", 2_000_000, 3_000_000, None, None, None)
R4 = GoldRow(f"{D168}#D5.K2.a", 600_000, 800_000, None, None, None)
R5 = GoldRow(f"{D168}#D5.K3.a", 100_000, 200_000, None, None, None)
AS_OF = date(2025, 3, 10)


def f_sample(
    rows: tuple[GoldRow, ...] = (R1, R2),
    as_of: date = AS_OF,
    sid: str = "F001",
    split: str = "dev",
    style: str = "legal",
    vehicle: str | None = "car",
) -> Sample:
    """A valid group F sample whose gold_total follows compute_total."""
    total = compute_total(rows, as_of)
    return Sample(
        id=sid,
        question="Lái ô tô vượt đèn đỏ và không thắt dây an toàn thì bị phạt bao nhiêu?",
        as_of=as_of,
        gold_provision_ids=tuple(r.provision_id for r in rows),
        gold_answer=gold_answer(rows, total),
        category="F",
        vehicle_type=vehicle,
        split=split,
        style=style,
        gold_rows=rows,
        gold_total=total,
    )


def f_dict(**over: Any) -> dict[str, Any]:
    """The JSON object of f_sample(), with keys replaced by `over`."""
    s = f_sample()
    row: dict[str, Any] = {
        "id": s.id,
        "question": s.question,
        "as_of": s.as_of.isoformat(),
        "gold_provision_ids": list(s.gold_provision_ids),
        "gold_answer": s.gold_answer,
        "category": "F",
        "vehicle_type": "car",
        "split": "dev",
        "style": "legal",
        "gold_rows": [dataclasses.asdict(r) for r in s.gold_rows or ()],
        "gold_total": dataclasses.asdict(s.gold_total) if s.gold_total else None,
    }
    row.update(over)
    return {k: v for k, v in row.items() if v is not Ellipsis}


def _write(tmp_path: Path, *rows: dict[str, Any]) -> Path:
    path = tmp_path / "set.jsonl"
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    path.write_text(text, encoding="utf-8")
    return path


def _error(tmp_path: Path, row: dict[str, Any]) -> None:
    path = _write(tmp_path, row)
    with pytest.raises(DatasetError) as exc:
        load_samples(path)
    assert str(exc.value).startswith(f"{path}:1")


def test_groups_include_f() -> None:
    assert GROUPS == ("A", "B", "C", "D", "E", "F")


def test_sample_last_two_fields_default_to_none() -> None:
    names = [f.name for f in dataclasses.fields(Sample)]
    assert names[-2:] == ["gold_rows", "gold_total"]
    a = Sample("A001", "q", AS_OF, ("x#D1",), "a", "A", None, "dev", "legal")
    assert a.gold_rows is None and a.gold_total is None


def test_valid_f_sample_loads_with_typed_rows_and_total(tmp_path: Path) -> None:
    (s,) = load_samples(_write(tmp_path, f_dict()))
    assert s.category == "F"
    assert s.gold_rows == (R1, R2)
    assert all(isinstance(r, GoldRow) for r in s.gold_rows)
    assert s.gold_total == GoldTotal(4_800_000, 7_000_000, 4)
    assert s.gold_provision_ids == (R1.provision_id, R2.provision_id)


@pytest.mark.parametrize("rows", [(R1, R2), (R1, R2, R3), (R1, R2, R3, R4)])
def test_two_to_four_rows_are_accepted(
    tmp_path: Path, rows: tuple[GoldRow, ...]
) -> None:
    s = f_sample(rows)
    path = tmp_path / "ok.jsonl"
    dump_samples([s], path)
    assert load_samples(path) == [s]


def test_pre_2025_f_sample_has_null_points_in_total(tmp_path: Path) -> None:
    rows = (
        GoldRow("100/2019/NĐ-CP#D5.K3.b", 800_000, 1_000_000, None, None, None),
        GoldRow("100/2019/NĐ-CP#D5.K3.c", 400_000, 600_000, None, None, None),
    )
    s = f_sample(rows, as_of=date(2023, 5, 1))
    assert s.gold_total is not None and s.gold_total.points is None
    path = tmp_path / "old.jsonl"
    dump_samples([s], path)
    assert load_samples(path) == [s]


def test_suspension_row_round_trips_with_zero_points_total(tmp_path: Path) -> None:
    rows = (
        dataclasses.replace(R1, suspension_min_months=10, suspension_max_months=12),
        R2,
    )
    s = f_sample(rows)
    assert s.gold_total is not None and s.gold_total.points == 0
    path = tmp_path / "susp.jsonl"
    dump_samples([s], path)
    assert load_samples(path) == [s]


def test_f_requires_gold_rows(tmp_path: Path) -> None:
    _error(tmp_path, f_dict(gold_rows=Ellipsis))


def test_f_requires_gold_total(tmp_path: Path) -> None:
    _error(tmp_path, f_dict(gold_total=Ellipsis))


def test_one_row_is_rejected(tmp_path: Path) -> None:
    rows = [dataclasses.asdict(R1)]
    total = dataclasses.asdict(compute_total([R1], AS_OF))
    _error(
        tmp_path,
        f_dict(gold_rows=rows, gold_total=total, gold_provision_ids=[R1.provision_id]),
    )


def test_five_rows_are_rejected(tmp_path: Path) -> None:
    rows = (R1, R2, R3, R4, R5)
    _error(
        tmp_path,
        f_dict(
            gold_rows=[dataclasses.asdict(r) for r in rows],
            gold_total=dataclasses.asdict(compute_total(rows, AS_OF)),
            gold_provision_ids=[r.provision_id for r in rows],
        ),
    )


def test_duplicate_provision_ids_are_rejected(tmp_path: Path) -> None:
    rows = (R1, dataclasses.replace(R1, fine_min=1, fine_max=2))
    _error(
        tmp_path,
        f_dict(
            gold_rows=[dataclasses.asdict(r) for r in rows],
            gold_total=dataclasses.asdict(compute_total(rows, AS_OF)),
            gold_provision_ids=[R1.provision_id, R1.provision_id],
        ),
    )


def test_gold_provision_ids_must_follow_row_order(tmp_path: Path) -> None:
    _error(tmp_path, f_dict(gold_provision_ids=[R2.provision_id, R1.provision_id]))


def test_gold_provision_ids_must_equal_row_ids(tmp_path: Path) -> None:
    _error(tmp_path, f_dict(gold_provision_ids=[R1.provision_id]))


@pytest.mark.parametrize(
    "key,value",
    [("fine_min", 1), ("fine_max", 7_000_001), ("points", 2), ("points", None)],
)
def test_gold_total_must_equal_compute_total(
    tmp_path: Path, key: str, value: int | None
) -> None:
    total = dataclasses.asdict(compute_total([R1, R2], AS_OF))
    total[key] = value
    _error(tmp_path, f_dict(gold_total=total))


def test_gold_total_points_must_be_null_before_2025(tmp_path: Path) -> None:
    rows = (
        GoldRow("100/2019/NĐ-CP#D5.K3.b", 800_000, 1_000_000, None, None, None),
        GoldRow("100/2019/NĐ-CP#D5.K3.c", 400_000, 600_000, None, None, None),
    )
    _error(
        tmp_path,
        f_dict(
            as_of="2023-05-01",
            gold_rows=[dataclasses.asdict(r) for r in rows],
            gold_provision_ids=[r.provision_id for r in rows],
            gold_total={"fine_min": 1_200_000, "fine_max": 1_600_000, "points": 0},
        ),
    )


def test_gold_row_with_an_extra_key_is_rejected(tmp_path: Path) -> None:
    rows = [{**dataclasses.asdict(R1), "note": "x"}, dataclasses.asdict(R2)]
    _error(tmp_path, f_dict(gold_rows=rows))


def test_gold_row_with_a_missing_key_is_rejected(tmp_path: Path) -> None:
    first = dataclasses.asdict(R1)
    del first["points"]
    _error(tmp_path, f_dict(gold_rows=[first, dataclasses.asdict(R2)]))


def test_gold_total_with_an_extra_or_missing_key_is_rejected(tmp_path: Path) -> None:
    total = dataclasses.asdict(compute_total([R1, R2], AS_OF))
    _error(tmp_path, f_dict(gold_total={**total, "extra": 1}))
    del total["points"]
    _error(tmp_path, f_dict(gold_total=total))


@pytest.mark.parametrize(
    "rows",
    ["rows", {"a": 1}, [1, 2], [[R1.provision_id], [R2.provision_id]]],
)
def test_gold_rows_wrong_shape_is_rejected(tmp_path: Path, rows: Any) -> None:
    _error(tmp_path, f_dict(gold_rows=rows))


@pytest.mark.parametrize(
    "key,value",
    [
        ("provision_id", 5),
        ("fine_min", "4000000"),
        ("fine_max", 6.5),
        ("points", "4"),
        ("suspension_min_months", "10"),
        ("suspension_max_months", [12]),
    ],
)
def test_gold_row_wrong_types_are_rejected(
    tmp_path: Path, key: str, value: Any
) -> None:
    first = {**dataclasses.asdict(R1), key: value}
    _error(tmp_path, f_dict(gold_rows=[first, dataclasses.asdict(R2)]))


@pytest.mark.parametrize(
    "total", ["x", [1, 2, 3], {"fine_min": "a", "fine_max": 1, "points": 0}]
)
def test_gold_total_wrong_shape_is_rejected(tmp_path: Path, total: Any) -> None:
    _error(tmp_path, f_dict(gold_total=total))


@pytest.mark.parametrize("key", ["gold_rows", "gold_total"])
def test_non_f_row_with_gold_keys_is_rejected(tmp_path: Path, key: str) -> None:
    base = f_dict()
    a_row = {
        **base,
        "category": "A",
        "id": "A001",
        "gold_provision_ids": ["168/2024/NĐ-CP#D6.K4.b"],
    }
    del a_row["gold_rows"], a_row["gold_total"]
    a_row[key] = base[key]
    _error(tmp_path, a_row)


def test_non_f_row_without_gold_keys_still_loads(tmp_path: Path) -> None:
    a_row = f_dict(
        category="A", id="A001", gold_provision_ids=["168/2024/NĐ-CP#D6.K4.b"]
    )
    del a_row["gold_rows"], a_row["gold_total"]
    (s,) = load_samples(_write(tmp_path, a_row))
    assert s.gold_rows is None and s.gold_total is None


def test_dump_omits_keys_when_none_and_writes_them_in_field_order(
    tmp_path: Path,
) -> None:
    a = Sample("A001", "q?", AS_OF, ("x#D1",), "a", "A", None, "dev", "legal")
    f = f_sample(
        (
            dataclasses.replace(R1, suspension_min_months=10, suspension_max_months=12),
            R2,
        )
    )
    path = tmp_path / "out.jsonl"
    dump_samples([a, f], path)
    first, second = (json.loads(line) for line in path.read_text("utf-8").splitlines())
    assert "gold_rows" not in first and "gold_total" not in first
    assert list(second)[-2:] == ["gold_rows", "gold_total"]
    assert list(second["gold_rows"][0]) == [x.name for x in dataclasses.fields(GoldRow)]
    assert list(second["gold_total"]) == ["fine_min", "fine_max", "points"]
    assert second["gold_rows"][0]["suspension_max_months"] == 12
    assert second["gold_rows"][1]["suspension_min_months"] is None
    assert load_samples(path) == [a, f]


@pytest.mark.parametrize(
    "name", ["luatgt-temporalqa-v1.jsonl", "luatgt-temporalqa-v2.jsonl"]
)
def test_existing_datasets_round_trip_byte_identical(tmp_path: Path, name: str) -> None:
    src = DATA / name
    out = tmp_path / name
    dump_samples(load_samples(src), out)
    assert out.read_bytes() == src.read_bytes()
