"""M9a step 1: building the v3 dataset from group F drafts (contract section 4).

Sources: the F contract section 4 (review.md block, edits, --take-per-split),
docs/product/evaluation.md section 11.6 (40 dev / 40 test of 44 drafted).
"""

import dataclasses
from pathlib import Path

import pytest

# isort: split
from eval.gold_total import GoldRow, compute_total, gold_answer

from eval.build_dataset import main
from eval.schema import Sample, dump_samples, load_samples
from tests.test_m9a_schema_f import AS_OF, D168, f_sample

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "eval" / "data" / "luatgt-temporalqa-v2.jsonl"


def draft(i: int, split: str, n_rows: int = 2) -> Sample:
    rows = tuple(
        GoldRow(
            f"{D168}#D{i}.K{k}.a",
            800_000 * k,
            1_000_000 * k,
            (2, 4, None)[(i + k) % 3],
            None,
            None,
        )
        for k in range(1, n_rows + 1)
    )
    return f_sample(
        rows,
        sid=f"F{i:03d}",
        split=split,
        style=("legal", "colloquial")[i % 2],
    )


def block(
    s: Sample, tick: str = "giữ", edits: tuple[str, ...] = ("",), note: str = ""
) -> str:
    box = {"giữ": "[x] giữ  [ ] sửa  [ ] bỏ", "sửa": "[ ] giữ  [x] sửa  [ ] bỏ"}.get(
        tick, "[ ] giữ  [ ] sửa  [x] bỏ"
    )
    lines = [f"## {s.id}", f"- Câu hỏi: {s.question}"]
    lines.append(f"- as_of: {s.as_of} · split: {s.split} · xe: {s.vehicle_type}")
    for n, r in enumerate(s.gold_rows or (), 1):
        lines.append(f"- Dòng {n}: {r.provision_id} · phạt 1–2 đồng · điểm — · tước —")
        lines.append("  > Phạt tiền từ 1 đồng đến 2 đồng.")
    lines.append("- Tổng: 1–2 đồng · điểm —")
    lines.append(f"- {box}")
    lines += [e for e in edits if e]
    return "\n".join(lines) + ("\n" + note if note else "") + "\n"


def setup(
    tmp_path: Path, drafts: list[Sample], blocks: list[str]
) -> tuple[Path, Path, list[str]]:
    folder = tmp_path / "drafts-f"
    folder.mkdir()
    dump_samples(drafts, folder / "drafts.jsonl")
    (folder / "review.md").write_text(
        "# header\n\n" + "\n".join(blocks), encoding="utf-8", newline="\n"
    )
    out = tmp_path / "v3.jsonl"
    argv = ["--drafts", str(folder), "--base", str(V2), "--out", str(out)]
    return folder, out, argv


def _single(
    tmp_path: Path, s: Sample, tick: str, edits: tuple[str, ...]
) -> tuple[int, Path]:
    _, out, argv = setup(tmp_path, [s], [block(s, tick, edits)])
    return main(argv), out


def test_kept_f_drafts_follow_the_base_rows_unchanged(tmp_path: Path) -> None:
    drafts = [draft(1, "dev"), draft(2, "dev", 3), draft(3, "test", 4)]
    _, out, argv = setup(tmp_path, drafts, [block(d) for d in drafts])
    assert main(argv) == 0
    assert load_samples(out) == load_samples(V2) + drafts
    assert out.read_text("utf-8").startswith(V2.read_text("utf-8"))


def test_dropped_f_draft_is_left_out(tmp_path: Path) -> None:
    a, b = draft(1, "dev"), draft(2, "dev")
    _, out, argv = setup(tmp_path, [a, b], [block(a, "bỏ"), block(b)])
    assert main(argv) == 0
    assert load_samples(out) == load_samples(V2) + [b]


def test_question_and_colloquial_edits_work_for_f(tmp_path: Path) -> None:
    s = draft(1, "dev")
    code, out = _single(
        tmp_path,
        s,
        "sửa",
        ("- Sửa câu hỏi: Câu mới?", "- Văn nói: phạt nhiêu vậy?"),
    )
    assert code == 0
    (got,) = load_samples(out)[-1:]
    assert (got.question, got.style) == ("phạt nhiêu vậy?", "colloquial")
    assert got.gold_rows == s.gold_rows and got.gold_total == s.gold_total


def test_sua_dong_sets_amounts_points_and_suspension_and_recomputes(
    tmp_path: Path,
) -> None:
    s = draft(1, "dev")
    edit = "- Sửa dòng 1: fine_min=5.000.000, fine_max=7000000, points=none, suspension=10-12"
    code, out = _single(tmp_path, s, "sửa", (edit,))
    assert code == 0
    got = load_samples(out)[-1]
    assert s.gold_rows is not None
    row1 = dataclasses.replace(
        s.gold_rows[0],
        fine_min=5_000_000,
        fine_max=7_000_000,
        points=None,
        suspension_min_months=10,
        suspension_max_months=12,
    )
    rows = (row1, s.gold_rows[1])
    total = compute_total(rows, AS_OF)
    assert total.points == 0  # a suspension means no points
    assert got.gold_rows == rows
    assert got.gold_total == total
    assert got.gold_answer == gold_answer(rows, total)
    assert got.gold_provision_ids == tuple(r.provision_id for r in rows)


def test_sua_dong_accepts_any_subset_of_keys(tmp_path: Path) -> None:
    s = draft(1, "dev")
    assert s.gold_rows is not None
    code, out = _single(tmp_path, s, "sửa", ("- Sửa dòng 2: points=9",))
    assert code == 0
    got = load_samples(out)[-1]
    assert got.gold_rows == (
        s.gold_rows[0],
        dataclasses.replace(s.gold_rows[1], points=9),
    )
    assert got.gold_total == compute_total(got.gold_rows or (), AS_OF)


def test_sua_dong_none_clears_a_suspension_and_points(tmp_path: Path) -> None:
    base = draft(1, "dev")
    assert base.gold_rows is not None
    rows = (
        dataclasses.replace(
            base.gold_rows[0],
            points=4,
            suspension_min_months=1,
            suspension_max_months=3,
        ),
        base.gold_rows[1],
    )
    s = f_sample(rows, sid="F001")
    assert s.gold_total is not None and s.gold_total.points == 0
    code, out = _single(
        tmp_path, s, "sửa", ("- Sửa dòng 1: suspension=none, points=2",)
    )
    assert code == 0
    got = load_samples(out)[-1]
    assert got.gold_rows is not None
    assert got.gold_rows[0].suspension_min_months is None
    assert got.gold_rows[0].suspension_max_months is None
    assert got.gold_rows[0].points == 2
    assert got.gold_total is not None and got.gold_total.points == 2
    assert got.gold_answer == gold_answer(got.gold_rows, got.gold_total)


def test_edits_to_two_rows_both_apply(tmp_path: Path) -> None:
    s = draft(1, "dev")
    assert s.gold_rows is not None
    edits = ("- Sửa dòng 1: fine_min=1.000.000", "- Sửa dòng 2: fine_max=9.000.000")
    code, out = _single(tmp_path, s, "sửa", edits)
    assert code == 0
    got = load_samples(out)[-1]
    assert got.gold_rows == (
        dataclasses.replace(s.gold_rows[0], fine_min=1_000_000),
        dataclasses.replace(s.gold_rows[1], fine_max=9_000_000),
    )


def test_bo_dong_removes_the_row_and_recomputes(tmp_path: Path) -> None:
    s = draft(1, "dev", 3)
    assert s.gold_rows is not None
    code, out = _single(tmp_path, s, "sửa", ("- Bỏ dòng 2",))
    assert code == 0
    got = load_samples(out)[-1]
    rows = (s.gold_rows[0], s.gold_rows[2])
    assert got.gold_rows == rows
    assert got.gold_provision_ids == tuple(r.provision_id for r in rows)
    total = compute_total(rows, AS_OF)
    assert got.gold_total == total
    assert got.gold_answer == gold_answer(rows, total)


def test_bo_dong_combined_with_a_row_edit(tmp_path: Path) -> None:
    s = draft(1, "dev", 3)
    assert s.gold_rows is not None
    # the edit names the row by its number on the sheet (before any removal)
    edits = ("- Sửa dòng 1: fine_max=2.000.000", "- Bỏ dòng 3")
    code, out = _single(tmp_path, s, "sửa", edits)
    assert code == 0
    got = load_samples(out)[-1]
    assert got.gold_rows == (
        dataclasses.replace(s.gold_rows[0], fine_max=2_000_000),
        s.gold_rows[1],
    )


@pytest.mark.parametrize(
    "n_rows,edits",
    [(2, ("- Bỏ dòng 1",)), (3, ("- Bỏ dòng 1", "- Bỏ dòng 3"))],
)
def test_fewer_than_two_rows_is_an_error_and_writes_nothing(
    tmp_path: Path,
    n_rows: int,
    edits: tuple[str, ...],
    capsys: pytest.CaptureFixture[str],
) -> None:
    s = draft(1, "dev", n_rows)
    code, out = _single(tmp_path, s, "sửa", edits)
    assert code != 0
    assert "F001" in capsys.readouterr().err
    assert not out.exists()


def _batch(dropped: frozenset[str] = frozenset()) -> tuple[list[Sample], list[str]]:
    drafts = [draft(i, "dev" if i <= 44 else "test") for i in range(1, 89)]
    blocks = [block(d, "bỏ" if d.id in dropped else "giữ") for d in drafts]
    return drafts, blocks


def test_take_per_split_keeps_the_first_40_kept_per_split_in_id_order(
    tmp_path: Path,
) -> None:
    dropped = frozenset({"F003", "F050"})
    drafts, blocks = _batch(dropped)
    _, out, argv = setup(tmp_path, drafts, blocks)
    assert main([*argv, "--take-per-split", "40"]) == 0
    kept = [d for d in drafts if d.id not in dropped]
    dev = [d for d in kept if d.split == "dev"][:40]
    test = [d for d in kept if d.split == "test"][:40]
    got = load_samples(out)
    assert got == load_samples(V2) + dev + test
    assert [s.id for s in got[-80:-40]][:3] == ["F001", "F002", "F004"]
    assert "F044" not in {s.id for s in got}  # past the 40th kept dev draft


def test_take_per_split_with_fewer_than_40_kept_names_split_and_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    dropped = frozenset(f"F{i:03d}" for i in range(45, 50))  # test keeps 39
    drafts, blocks = _batch(dropped)
    _, out, argv = setup(tmp_path, drafts, blocks)
    assert main([*argv, "--take-per-split", "40"]) != 0
    err = capsys.readouterr().err
    assert "test" in err and "39" in err
    assert not out.exists()


def test_without_take_per_split_every_kept_draft_is_written(tmp_path: Path) -> None:
    dropped = frozenset({"F003", "F050"})
    drafts, blocks = _batch(dropped)
    _, out, argv = setup(tmp_path, drafts, blocks)
    assert main(argv) == 0
    kept = [d for d in drafts if d.id not in dropped]
    assert load_samples(out) == load_samples(V2) + kept
    assert len(kept) == 86
