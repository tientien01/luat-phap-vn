"""Dataset schema tests: load_samples / dump_samples (plan M3, Interfaces)."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

# isort: split
from eval.schema import (
    GROUPS,
    SPLITS,
    STYLES,
    DatasetError,
    Sample,
    dump_samples,
    load_samples,
)


def _row(**over: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": "A-001",
        "question": "Vượt đèn đỏ bị phạt bao nhiêu?",
        "as_of": "2025-01-01",
        "gold_provision_ids": ["168/2024/NĐ-CP#D7.K4.a"],
        "gold_answer": "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng",
        "category": "A",
        "vehicle_type": "car",
        "split": "dev",
        "style": "legal",
    }
    row.update(over)
    return row


def _write(tmp_path: Path, lines: list[str]) -> Path:
    path = tmp_path / "set.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _jsonl(*rows: dict[str, Any]) -> list[str]:
    return [json.dumps(r, ensure_ascii=False) for r in rows]


def _error(tmp_path: Path, lines: list[str]) -> tuple[str, Path]:
    path = _write(tmp_path, lines)
    with pytest.raises(DatasetError) as exc:
        load_samples(path)
    return str(exc.value), path


def test_enums_match_contract() -> None:
    assert GROUPS == ("A", "B", "C", "D", "E", "F")
    assert SPLITS == ("dev", "test")
    assert STYLES == ("legal", "colloquial")


def test_dataset_error_is_value_error() -> None:
    assert issubclass(DatasetError, ValueError)


def test_load_valid_sample_converts_types(tmp_path: Path) -> None:
    path = _write(tmp_path, _jsonl(_row(vehicle_type=None)))
    assert load_samples(path) == [
        Sample(
            id="A-001",
            question="Vượt đèn đỏ bị phạt bao nhiêu?",
            as_of=date(2025, 1, 1),
            gold_provision_ids=("168/2024/NĐ-CP#D7.K4.a",),
            gold_answer="Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng",
            category="A",
            vehicle_type=None,
            split="dev",
            style="legal",
        )
    ]


def test_load_skips_blank_lines(tmp_path: Path) -> None:
    lines = _jsonl(_row(id="a"))
    lines += ["", "   "]
    lines += _jsonl(_row(id="b"))
    path = _write(tmp_path, lines)
    assert [s.id for s in load_samples(path)] == ["a", "b"]


def test_invalid_json_names_path_and_line(tmp_path: Path) -> None:
    msg, path = _error(tmp_path, [*_jsonl(_row()), "{not json"])
    assert msg.startswith(f"{path}:2")


def test_line_number_counts_blank_lines(tmp_path: Path) -> None:
    msg, path = _error(tmp_path, [*_jsonl(_row()), "", "{not json"])
    assert msg.startswith(f"{path}:3")


def test_missing_field_names_path_and_line(tmp_path: Path) -> None:
    row = _row()
    del row["gold_answer"]
    msg, path = _error(tmp_path, _jsonl(row))
    assert msg.startswith(f"{path}:1")


def test_unknown_field_names_path_and_line(tmp_path: Path) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(extra="x")))
    assert msg.startswith(f"{path}:1")


@pytest.mark.parametrize(
    "field,value",
    [
        ("question", 5),
        ("gold_provision_ids", "168/2024/NĐ-CP#D7"),
        ("gold_answer", None),
        ("vehicle_type", 3),
    ],
)
def test_wrong_type_names_path_and_line(
    tmp_path: Path, field: str, value: object
) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(**{field: value})))
    assert msg.startswith(f"{path}:1")


@pytest.mark.parametrize(
    "field,value", [("category", "G"), ("split", "train"), ("style", "slang")]
)
def test_value_outside_enum_names_path_and_line(
    tmp_path: Path, field: str, value: str
) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(**{field: value})))
    assert msg.startswith(f"{path}:1")


@pytest.mark.parametrize("value", ["01/01/2025", "2025-13-01", "2025"])
def test_non_iso_date_names_path_and_line(tmp_path: Path, value: str) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(as_of=value)))
    assert msg.startswith(f"{path}:1")


@pytest.mark.parametrize("field", ["id", "question"])
def test_empty_id_or_question_names_path_and_line(tmp_path: Path, field: str) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(**{field: ""})))
    assert msg.startswith(f"{path}:1")


def test_duplicate_id_names_second_line(tmp_path: Path) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(id="x"), _row(id="y"), _row(id="x")))
    assert msg.startswith(f"{path}:3")


@pytest.mark.parametrize("group", ["A", "B", "C", "D"])
def test_empty_gold_ids_rejected_in_groups_a_to_d(tmp_path: Path, group: str) -> None:
    msg, path = _error(tmp_path, _jsonl(_row(category=group, gold_provision_ids=[])))
    assert msg.startswith(f"{path}:1")


def test_empty_gold_ids_allowed_in_group_e(tmp_path: Path) -> None:
    path = _write(tmp_path, _jsonl(_row(category="E", gold_provision_ids=[])))
    assert load_samples(path)[0].gold_provision_ids == ()


def test_dump_then_load_round_trips(tmp_path: Path) -> None:
    samples = [
        Sample(
            id="B-007",
            question="Năm 2020 vượt đèn đỏ bằng xe máy bị phạt bao nhiêu?",
            as_of=date(2020, 6, 1),
            gold_provision_ids=("100/2019/NĐ-CP#D6.K4.c", "100/2019/NĐ-CP#D6"),
            gold_answer="Phạt tiền từ 600.000 đồng đến 1.000.000 đồng",
            category="B",
            vehicle_type="motorbike",
            split="test",
            style="colloquial",
        ),
        Sample(
            id="E-001",
            question="Thủ đô của Pháp là gì?",
            as_of=date(2025, 1, 1),
            gold_provision_ids=(),
            gold_answer="KHÔNG TÌM THẤY QUY ĐỊNH",
            category="E",
            vehicle_type=None,
            split="dev",
            style="legal",
        ),
    ]
    path = tmp_path / "out.jsonl"
    dump_samples(samples, path)
    assert load_samples(path) == samples


def test_dump_writes_utf8_unescaped_lf_lines(tmp_path: Path) -> None:
    path = tmp_path / "out.jsonl"
    dump_samples([load_samples(_write(tmp_path, _jsonl(_row())))[0]], path)
    raw = path.read_bytes()
    assert b"\r\n" not in raw
    assert raw.endswith(b"\n")
    text = raw.decode("utf-8")
    assert "Vượt đèn đỏ" in text
    assert "\\u" not in text
    assert len(text.splitlines()) == 1
