"""M9a step 1, round 1 review fixes R1-R10 (contract section 8) and coverage
gaps that already hold. Sources: the F contract section 8, docs/product/
evaluation.md section 11.6, docs/product/agent.md section 17.3.

Tests marked (a) fail until R1-R10 exist; the rest guard behaviour that holds.
"""

import dataclasses
import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

# isort: split
from eval.build_dataset import main as build_main
from eval.build_dataset import parse_review
from eval.draft_multi import MAX_REUSE, PROMPT_VERSION
from eval.gold_total import GoldRow, compute_total
from eval.schema import DatasetError, Sample, load_samples
from eval.split import clause_key
from eval.validate_dataset import validate
from luatgt.llm import FakeChat
from tests.test_m9a_build_f import block, draft, setup
from tests.test_m9a_draft_multi import (
    PERIODS,
    World,
    _index,
    make_world,
    period_of,
    prompt_of,
    run,
)
from tests.test_m9a_schema_f import AS_OF, D168, R1, R2, f_dict, f_sample
from tests.test_m9a_validate_lint_f import (
    D100,
    GA,
    GB,
    _f_batch,
    _flags,
    _lint_corpus,
)

# --- helpers -----------------------------------------------------------------


def edit_records(
    world: World, fn: Callable[[dict[str, Any], int | None], None]
) -> World:
    """Rewrite violations.jsonl through fn(record, clause index or None for decoys)."""
    out = []
    for line in world.violations.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        art = int(rec["provision_id"].partition("#D")[2].split(".")[0])
        fn(rec, None if art >= 900 else _index(rec["provision_id"]))
        out.append(json.dumps(rec, ensure_ascii=False))
    world.violations.write_text("\n".join(out) + "\n", encoding="utf-8")
    return world


def fresh(tmp_path: Path, n: int = 120) -> World:
    return make_world(tmp_path / "world", n)


def drafted(
    world: World, tmp_path: Path, per_split: int = 6, reply: str = "Câu hỏi thử?"
) -> tuple[int, Path, list[Sample], FakeChat]:
    out = tmp_path / "out"
    code, chat = run(world, out, per_split, chat=FakeChat(lambda m: reply))
    path = out / "drafts.jsonl"
    return code, out, load_samples(path) if path.exists() else [], chat


def _pid_index(pid: str) -> int:
    return _index(pid)


# --- R1 ---------------------------------------------------------------------


def test_r1_prompt_version_is_v2() -> None:  # (a)
    assert PROMPT_VERSION == "draft-f-v2"


def test_r1_prompt_asks_for_one_behavior_per_row(tmp_path: Path) -> None:  # (a)
    code, _, _, chat = drafted(fresh(tmp_path), tmp_path)
    assert code == 0 and chat.calls
    for messages in chat.calls:
        text = prompt_of(messages).lower()
        assert "một" in text and "hành vi" in text


@pytest.mark.parametrize(
    "reply,want",
    [
        (
            '"Câu hỏi: Lái xe máy vượt đèn đỏ\nvà đi ngược chiều?"\n',
            "Lái xe máy vượt đèn đỏ và đi ngược chiều?",
        ),
        (
            "“Câu hỏi: Lái ô tô sai làn phạt bao nhiêu?”",
            "Lái ô tô sai làn phạt bao nhiêu?",
        ),
        ("Câu hỏi:   Đi ngược chiều bị phạt sao?\n\n", "Đi ngược chiều bị phạt sao?"),
        ("Dòng một\nDòng hai\n", "Dòng một Dòng hai"),
    ],
)
def test_r1_question_joins_lines_and_strips_quotes_and_label(
    tmp_path: Path, reply: str, want: str
) -> None:  # (a)
    code, _, drafts, _ = drafted(fresh(tmp_path), tmp_path, reply=reply)
    assert code == 0
    assert {d.question for d in drafts} == {want}


# --- R2 ---------------------------------------------------------------------


def test_r2_review_quotes_every_source_id_with_its_prefix(
    tmp_path: Path,
) -> None:  # (a)
    def sources(rec: dict[str, Any], i: int | None) -> None:
        pid = rec["provision_id"]
        rec["source_ids"] = [clause_key(pid), pid]

    world = edit_records(fresh(tmp_path), sources)
    code, out, drafts, _ = drafted(world, tmp_path)
    assert code == 0
    sheet = (out / "review.md").read_text(encoding="utf-8")
    for d in drafts:
        body = sheet.split(f"## {d.id}\n")[1].split("\n## ")[0]
        rows = d.gold_rows or ()
        for n, r in enumerate(rows, 1):
            start = body.index(f"- Dòng {n}:")
            end = body.index(f"- Dòng {n + 1}:") if n < len(rows) else len(body)
            part = body[start:end]
            lo = f"{r.fine_min:,}".replace(",", ".")
            assert f"  > [{clause_key(r.provision_id)}] " in part
            assert f"  > [{r.provision_id}] " in part
            clause_line = next(
                x
                for x in part.splitlines()
                if x.startswith(f"  > [{clause_key(r.provision_id)}] ")
            )
            assert f"Phạt tiền từ {lo} đồng" in clause_line


# --- R3 ---------------------------------------------------------------------


def test_r3_missing_source_version_fails_and_writes_nothing(
    tmp_path: Path,
) -> None:  # (a)
    def ghost(rec: dict[str, Any], i: int | None) -> None:
        rec["source_ids"] = [
            rec["provision_id"],
            rec["provision_id"].split("#")[0] + "#D999.K9",
        ]

    world = edit_records(fresh(tmp_path), ghost)
    code, out, _, _ = drafted(world, tmp_path)
    assert code != 0
    assert not (out / "drafts.jsonl").exists() and not (out / "review.md").exists()


def test_r3_row_without_a_version_valid_at_as_of_fails(tmp_path: Path) -> None:  # (a)
    world = fresh(tmp_path)
    for path in world.corpus.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["document_id"] == "46/2016/NĐ-CP":
            data["versions"] = []
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code, out, _, _ = drafted(world, tmp_path, per_split=44)
    assert code != 0
    assert not (out / "drafts.jsonl").exists() and not (out / "review.md").exists()


# --- R4 ---------------------------------------------------------------------


def test_r4_ids_are_not_grouped_by_period_and_stay_deterministic(
    tmp_path: Path,
) -> None:  # (a)
    world = fresh(tmp_path, 200)
    code, out, drafts, _ = drafted(world, tmp_path, per_split=44)
    assert code == 0
    assert [d.split for d in drafts] == ["dev"] * 44 + ["test"] * 44
    for lo in (0, 44):
        mine = [period_of(d.as_of) for d in drafts[lo : lo + 44]]
        assert [mine.count(p) for p in range(5)] == [3, 5, 8, 12, 16]
        assert set(mine[:40]) == set(range(5))  # --take-per-split 40 keeps every period
        assert len(set(mine[40:])) >= 2  # the 4 spare ids are not one period
        changes = sum(a != b for a, b in pairwise(mine))
        assert changes >= 15, f"ids look grouped by period ({changes} changes)"
    first = (out / "drafts.jsonl").read_bytes()
    assert (
        run(
            world,
            out,
            44,
            0,
            "--force",
            chat=FakeChat(lambda m: "Câu hỏi thử?"),
        )[0]
        == 0
    )
    assert (out / "drafts.jsonl").read_bytes() == first


# --- R5 ---------------------------------------------------------------------


def _sheet(*lines: str, tick: str = "sửa") -> str:
    box = {"sửa": "[ ] giữ  [x] sửa  [ ] bỏ", "bỏ": "[ ] giữ  [ ] sửa  [x] bỏ"}[tick]
    return "\n".join(["## F001", "- Câu hỏi: q?", f"- {box}", *lines]) + "\n"


@pytest.mark.parametrize(
    "bad",
    [
        "- Sửa dòng 1 fine_min=5",
        "- Sửa giá: 1",
        "- Bỏ hàng 2",
        "- Sửa dòng x: fine_min=5",
        "- Văn nói",
    ],
)
def test_r5_unknown_edit_line_is_a_problem_naming_id_and_line(bad: str) -> None:  # (a)
    _, problems = parse_review(_sheet("- Sửa dòng 2: points=2", bad))
    assert any("F001" in p and bad.strip() in p for p in problems), problems


@pytest.mark.parametrize(
    "lines",
    [
        ("- Sửa dòng 1: fine_min=1", "- Sửa dòng 1: fine_max=2"),
        ("- Bỏ dòng 2", "- Bỏ dòng 2"),
        ("- Sửa dòng 2: points=2", "- Bỏ dòng 2"),
    ],
)
def test_r5_two_actions_on_one_row_are_a_problem(lines: tuple[str, ...]) -> None:  # (a)
    _, problems = parse_review(_sheet(*lines))
    assert any("F001" in p for p in problems), problems


def test_r5_distinct_rows_are_fine() -> None:
    _, problems = parse_review(
        _sheet("- Sửa dòng 1: fine_min=1", "- Sửa dòng 2: fine_max=2", "- Bỏ dòng 3")
    )
    assert problems == []


def test_r5_problem_sheet_writes_nothing(tmp_path: Path) -> None:  # (a)
    s = draft(1, "dev", 3)
    _, out, argv = setup(
        tmp_path,
        [s],
        [block(s, "sửa", ("- Sửa dòng 1: fine_min=1", "- Sửa dòng 1: fine_max=9"))],
    )
    assert build_main(argv) != 0
    assert not out.exists()


# --- R6 ---------------------------------------------------------------------


def _write_row(tmp_path: Path, rows: tuple[GoldRow, ...]) -> None:
    total = dataclasses.asdict(compute_total(rows, AS_OF))
    row = f_dict(
        gold_rows=[dataclasses.asdict(r) for r in rows],
        gold_total=total,
        gold_provision_ids=[r.provision_id for r in rows],
    )
    # R10: keep the answer consistent so only R6 can be the reason
    row["gold_answer"] = f_sample(rows).gold_answer
    path = tmp_path / "set.jsonl"
    path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    with pytest.raises(DatasetError):
        load_samples(path)


@pytest.mark.parametrize(
    "change",
    [
        {"suspension_min_months": 10},
        {"suspension_max_months": 12},
        {"suspension_min_months": 0, "suspension_max_months": 12},
        {"suspension_min_months": 13, "suspension_max_months": 12},
        {"suspension_min_months": -1, "suspension_max_months": 12},
        {"fine_min": -5, "fine_max": 10},
        {"points": -1},
    ],
)
def test_r6_schema_rejects_bad_suspension_and_negative_numbers(
    tmp_path: Path, change: dict[str, int]
) -> None:  # (a)
    _write_row(tmp_path, (dataclasses.replace(R1, **change), R2))


@pytest.mark.parametrize(
    "edit",
    [
        "suspension=13-12",
        "suspension=0-12",
        "suspension=10",
        "fine_min=-5",
        "points=-1",
    ],
)
def test_r6_review_edit_with_bad_numbers_is_an_error(
    tmp_path: Path, edit: str
) -> None:  # (a)
    s = draft(1, "dev")
    _, out, argv = setup(tmp_path, [s], [block(s, "sửa", (f"- Sửa dòng 1: {edit}",))])
    assert build_main(argv) != 0
    assert not out.exists()


# --- R7 ---------------------------------------------------------------------


def _drop_clause_version(data: dict[str, Any]) -> None:
    data["versions"] = [
        v for v in data["versions"] if v["provision_id"] != f"{D168}#D6.K3"
    ]


def _lint_mut(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    sample: Sample,
    mutate: Callable[[dict[str, Any]], None],
) -> tuple[int, set[tuple[str, str]]]:
    from eval.lint_dataset import main as lint_main
    from eval.schema import dump_samples

    tmp_path.mkdir(exist_ok=True)
    corpus = _lint_corpus(tmp_path)
    for path in corpus.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["document_id"] == D168:
            mutate(data)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    data_path = tmp_path / "set.jsonl"
    dump_samples([sample], data_path)
    argv = [
        str(data_path),
        "--corpus",
        str(corpus),
        "--accepted",
        str(tmp_path / "none.txt"),
    ]
    code = lint_main(argv)
    pairs = set()
    for line in capsys.readouterr().err.splitlines():
        sid, _, rest = line.partition(" ")
        pairs.add((sid, rest.partition(":")[0]))
    return code, pairs


def test_r7_row_without_a_version_at_as_of_is_f_no_version(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:  # (a)
    sample = f_sample((GA, GB), as_of=date(2024, 6, 1))  # 168/2024 starts 2025
    code, flags = _flags(tmp_path, capsys, sample)
    assert code == 1
    assert ("F001", "F-no-version") in flags
    assert ("F001", "F-amount") not in flags


def test_r7_ancestor_without_a_version_at_as_of_is_f_no_version(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:  # (a)
    code, flags = _lint_mut(tmp_path, capsys, f_sample((GA, GB)), _drop_clause_version)
    assert code == 1
    assert ("F001", "F-no-version") in flags
    assert ("F001", "F-amount") not in flags


# --- R8 ---------------------------------------------------------------------


@pytest.mark.parametrize("n,n_test", [(7, 3), (7, 4), (5, 2), (81, 40)])
def test_r8_odd_f_count_is_a_problem(n: int, n_test: int) -> None:  # (a)
    from tests.test_m9a_validate_lint_f import CORPUS, CURRENT

    problems = validate(_f_batch(n, n_test), CORPUS, CURRENT)
    assert any("group F" in p for p in problems), problems


# --- R9 ---------------------------------------------------------------------

MONEY = ["300.000 đồng", "300000 đồng", "5 triệu đồng", "300.000đ"]


def test_r9_behaviors_naming_an_amount_are_never_drafted(tmp_path: Path) -> None:  # (a)
    def money(rec: dict[str, Any], i: int | None) -> None:
        if i is not None and i < 100:
            rec["behavior_text"] += f" và nộp {MONEY[i % 4]}"

    code, _, drafts, _ = drafted(edit_records(fresh(tmp_path, 200), money), tmp_path, 8)
    assert code == 0
    used = {_pid_index(p) for d in drafts for p in d.gold_provision_ids}
    assert used and min(used) >= 100


def test_r9_non_money_numbers_do_not_exclude(tmp_path: Path) -> None:
    def units(rec: dict[str, Any], i: int | None) -> None:
        rec["behavior_text"] += " vượt 10 km/h, 50 miligam, 20 %, điều 5"

    code, _, drafts, _ = drafted(edit_records(fresh(tmp_path), units), tmp_path)
    assert code == 0 and len(drafts) == 12


# --- R10 --------------------------------------------------------------------


@pytest.mark.parametrize("answer", ["Phạt khoảng 5 triệu.", " "])
def test_r10_gold_answer_must_equal_the_generated_text(
    tmp_path: Path, answer: str
) -> None:  # (a)
    path = tmp_path / "set.jsonl"
    path.write_text(
        json.dumps(f_dict(gold_answer=answer), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(DatasetError):
        load_samples(path)


def test_r10_generated_answer_still_loads(tmp_path: Path) -> None:
    path = tmp_path / "set.jsonl"
    path.write_text(json.dumps(f_dict(), ensure_ascii=False) + "\n", encoding="utf-8")
    assert load_samples(path)[0].gold_answer == f_sample().gold_answer


# --- (b) coverage gaps that hold now ------------------------------------------


def test_points_on_a_pre_2025_record_become_none(tmp_path: Path) -> None:
    def points(rec: dict[str, Any], i: int | None) -> None:
        if str(rec["valid_from"]) < "2025-01-01":
            rec["points_deducted"] = 4

    code, _, drafts, _ = drafted(edit_records(fresh(tmp_path), points), tmp_path, 12)
    assert code == 0
    old = [d for d in drafts if d.as_of < date(2025, 1, 1)]
    assert old
    for d in old:
        assert all(r.points is None for r in d.gold_rows or ())
        assert d.gold_total is not None and d.gold_total.points is None


def test_quy_dinh_tai_behaviors_are_never_drafted(tmp_path: Path) -> None:
    def refer(rec: dict[str, Any], i: int | None) -> None:
        if i is not None and i < 100:
            rec["behavior_text"] += " vi phạm quy định tại điểm a khoản 2 Điều này"

    code, _, drafts, _ = drafted(edit_records(fresh(tmp_path, 200), refer), tmp_path, 8)
    assert code == 0
    used = {_pid_index(p) for d in drafts for p in d.gold_provision_ids}
    assert used and min(used) >= 100


def test_no_draft_has_two_speed_or_two_alcohol_rows(tmp_path: Path) -> None:
    def themes(rec: dict[str, Any], i: int | None) -> None:
        if i is not None and i % 5 == 0:
            rec["behavior_text"] += " quá tốc độ quy định"
        if i is not None and i % 7 == 1:
            rec["behavior_text"] += " có nồng độ cồn"

    code, _, drafts, _ = drafted(
        edit_records(fresh(tmp_path, 200), themes), tmp_path, 20
    )
    assert code == 0
    for d in drafts:
        idx = [_pid_index(p) for p in d.gold_provision_ids]
        assert sum(i % 5 == 0 for i in idx) <= 1, d.id
        assert sum(i % 7 == 1 for i in idx) <= 1, d.id


def test_no_clause_is_used_by_more_than_max_reuse_drafts_per_split(
    tmp_path: Path,
) -> None:
    assert MAX_REUSE <= 5
    code, _, drafts, _ = drafted(fresh(tmp_path, 200), tmp_path, 44)
    assert code == 0
    for split in ("dev", "test"):
        use = Counter(
            clause_key(p)
            for d in drafts
            if d.split == split
            for p in d.gold_provision_ids
        )
        assert max(use.values()) <= MAX_REUSE, use.most_common(1)


def test_lint_f_amount_does_not_match_inside_a_longer_number(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def longer(data: dict[str, Any]) -> None:
        for v in data["versions"]:
            if v["provision_id"] == f"{D168}#D7.K4":
                v["content"] = (
                    "Phạt tiền từ 14.000.000 đồng đến 16.000.000 đồng đối với người điều khiển xe:"
                )

    code, flags = _lint_mut(tmp_path, capsys, f_sample((GA, GB)), longer)
    assert code == 1 and flags == {("F001", "F-amount")}


def test_lint_f_amount_found_only_in_an_ancestor_article_is_accepted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def article_only(data: dict[str, Any]) -> None:
        for v in data["versions"]:
            if v["provision_id"] == f"{D168}#D7.K4":
                v["content"] = "Phạt tiền theo quy định sau:"
            if v["provision_id"] == f"{D168}#D7":
                v["content"] = "Mức phạt từ 4.000.000 đồng đến 6.000.000 đồng"

    assert _lint_mut(tmp_path, capsys, f_sample((GA, GB)), article_only) == (0, set())


def test_lint_f_amount_flags_a_fine_min_only_mismatch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    off = dataclasses.replace(GA, fine_min=3_900_000)
    code, flags = _flags(tmp_path, capsys, f_sample((off, GB)))
    assert code == 1 and flags == {("F001", "F-amount")}


def test_lint_f_dup_clause_does_not_fire_for_distinct_clauses(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, flags = _flags(tmp_path, capsys, f_sample((GA, GB)))
    assert (code, flags) == (0, set())


def test_lint_f_points_zero_before_2025_still_flags(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = (
        GoldRow(f"{D100}#D5.K3.b", 800_000, 1_000_000, 0, None, None),
        GoldRow(f"{D100}#D5.K4.c", 800_000, 1_000_000, None, None, None),
    )
    code, flags = _flags(tmp_path, capsys, f_sample(rows, as_of=date(2024, 6, 1)))
    assert code == 1 and flags == {("F001", "F-points-before-2025")}


def test_periods_constant_matches_contract() -> None:
    assert len(PERIODS) == 5 and re.fullmatch(r"draft-f-v\d+", PROMPT_VERSION)
