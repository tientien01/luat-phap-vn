"""Consolidation tests on real Decree 100/2019, 123/2021, 168/2024 excerpts."""

from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import (
    Command,
    amended_document,
    amendment_commands,
    block_units,
    effective_article,
    effective_dates,
    flatten,
    parse_targets,
)
from luatgt.ingest.parse import parse

FIX = Path(__file__).resolve().parent / "fixtures"
D100 = "100/2019/NĐ-CP"


def _lines(rel: str) -> list[str]:
    return (FIX / rel).read_text(encoding="utf-8").splitlines()


def test_flatten_ids_parents_and_order() -> None:
    provs = flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))
    ids = [p.id for p in provs]
    assert ids[0] == f"{D100}#D6"
    assert ids[1] == f"{D100}#D6.K1" and ids[2] == f"{D100}#D6.K1.a"
    assert len(ids) == len(set(ids))
    by_id = {p.id: p for p in provs}
    point = by_id[f"{D100}#D6.K6.a"]
    assert point.parent_id == f"{D100}#D6.K6" and (point.clause, point.point) == (
        "6",
        "a",
    )
    assert by_id[f"{D100}#D6"].heading.startswith("Xử phạt người điều khiển xe mô tô")
    assert by_id[f"{D100}#D6.K5"].text.startswith("Phạt tiền từ")


def test_quoted_lines_keep_breaks_for_reparsing() -> None:
    [art] = parse([_lines("123-2021-ND-CP/article2.txt")])
    cmd = next(p for c in art.clauses for p in c.points if "khoản 5 Điều 6" in p.text)
    quoted = cmd.text.split("“", 1)[1]
    assert quoted.startswith("5. Phạt tiền")
    assert "\na) Đi ngược chiều" in quoted and "\nb) Không nhường đường" in quoted


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("điểm h khoản 2 Điều 2", [("2", "2", "h")]),
        (
            "điểm i, điểm k khoản 2; điểm đ khoản 4 Điều 6",
            [("6", "2", "i"), ("6", "2", "k"), ("6", "4", "đ")],
        ),
        ("điểm a, b và c khoản 2 Điều 5", [("5", "2", x) for x in "abc"]),
        ("Điều 5, Điều 6, Điều 7", [(x, None, None) for x in "567"]),
        (
            "khoản 1; điểm c khoản 2; khoản 7a Điều 23",
            [("23", "1", None), ("23", "2", "c"), ("23", "7a", None)],
        ),
        ("Điểm a và điểm b khoản 2 Điều 42", [("42", "2", "a"), ("42", "2", "b")]),
    ],
)
def test_parse_targets(
    text: str, expected: list[tuple[str, str | None, str | None]]
) -> None:
    assert parse_targets(text) == (expected, True)


def test_parse_targets_resolves_this_article_and_flags_dangling() -> None:
    assert parse_targets("điểm b khoản 1 Điều này", "9") == ([("9", "1", "b")], True)
    assert parse_targets("khoản 2") == ([], False)
    assert parse_targets("khoản 2", "4") == ([("4", "2", None)], True)


def test_decree_123_commands_on_decree_100() -> None:
    [art] = parse([_lines("123-2021-ND-CP/article2.txt")])
    assert amended_document(art) == D100
    cmds, bad = amendment_commands("123/2021/NĐ-CP", art)
    assert Counter(c.op for c in cmds) == {"amend": 80, "insert": 16, "repeal": 10}
    # phrase-level edits ("Thay cụm từ ...") go to manual review in v1
    assert len(bad) == 26 and all(b.reason.startswith("phrase-level") for b in bad)
    by_target = {c.targets: c for c in cmds}
    k5 = by_target[(("6", "5", None),)]
    assert k5.op == "amend" and k5.block.startswith("5. Phạt tiền")
    ins = next(c for c in cmds if c.op == "insert" and c.targets == (("6", "3", "m"),))
    assert [u.id.split("#")[1] for u in block_units(D100, ins.block, "6", "3")] == [
        "D6.K3.n",
        "D6.K3.o",
    ]
    rep = next(c for c in cmds if c.op == "repeal" and c.targets[0][0] == "6")
    assert rep.targets == (("6", "2", "i"), ("6", "2", "k"), ("6", "4", "đ"))
    intro = next(c for c in cmds if c.part == "intro")
    assert intro.targets == (("44", "3", None),)


def test_amended_clause_block_reparses_into_units() -> None:
    [art] = parse([_lines("123-2021-ND-CP/article2.txt")])
    cmds, _ = amendment_commands("123/2021/NĐ-CP", art)
    k5: Command = next(c for c in cmds if c.targets == (("6", "5", None),))
    units = block_units(D100, k5.block, "6", "5")
    assert [u.id.split("#")[1] for u in units] == ["D6.K5", "D6.K5.a", "D6.K5.b"]
    assert units[0].text.startswith("Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng")
    assert "Cấm đi ngược chiều" in units[1].text  # nested quote kept


def test_decree_168_article_52_repeals_most_of_decree_100() -> None:
    arts = parse([_lines("168-2024-ND-CP/articles52-55.txt")])
    assert amended_document(arts[0]) == D100
    cmds, bad = amendment_commands("168/2024/NĐ-CP", arts[0])
    assert Counter(c.op for c in cmds) == {"repeal": 15, "amend": 13, "insert": 1}
    assert len(bad) == 4  # "Bỏ cụm từ ..." edits
    repealed = {t for c in cmds if c.op == "repeal" for t in c.targets}
    assert {(str(n), None, None) for n in range(5, 12)} <= repealed


# Oracle: SPEC §3.1 document validity and staged-dates tables.
def test_effective_dates_match_spec_tables() -> None:
    arts = parse([_lines("168-2024-ND-CP/articles52-55.txt")])
    start, staged, unparsed = effective_dates(effective_article(arts))  # type: ignore[arg-type]
    assert start == date(2025, 1, 1)
    assert staged == [
        (("6", "3", "m"), date(2026, 1, 1)),
        (("26", "4", "e"), date(2026, 1, 1)),
        (("27", "1", "b"), date(2026, 1, 1)),
    ]
    assert len(unparsed) == 1 and "điểm b khoản 1 Điều 32" in unparsed[0]
    [a123] = parse([_lines("123-2021-ND-CP/article4.txt")])
    assert effective_dates(a123) == (date(2022, 1, 1), [], [])


def test_effective_dates_law_phrasings() -> None:
    law35 = parse(
        [
            [
                "Điều 85. Hiệu lực thi hành",
                "1. Luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2025, trừ trường hợp quy định tại khoản 2 Điều này.",
                "2. Điểm a và điểm b khoản 2 Điều 42, Điều 43, Điều 50, khoản 1 Điều 84 của Luật này có hiệu lực thi hành từ ngày 01 tháng 10 năm 2024.",
            ]
        ]
    )
    start, staged, _ = effective_dates(law35[0])
    assert start == date(2025, 1, 1)
    assert [t for t, _ in staged] == [
        ("42", "2", "a"),
        ("42", "2", "b"),
        ("43", None, None),
        ("50", None, None),
        ("84", "1", None),
    ]
    assert {d for _, d in staged} == {date(2024, 10, 1)}
