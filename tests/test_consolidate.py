"""Consolidation tests on real Decree 100/2019, 123/2021, 168/2024 excerpts."""

import itertools
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import (
    Command,
    Consolidation,
    Event,
    Target,
    Version,
    amended_document,
    amendment_commands,
    article_text,
    as_of,
    block_units,
    consolidate,
    effective_article,
    effective_dates,
    flatten,
    parse_phrases,
    parse_targets,
    run,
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
    # 26 phrase-level sentences ("Thay cụm từ ...") hold 27 phrase edits
    assert Counter(c.op for c in cmds) == {
        "amend": 80,
        "insert": 16,
        "repeal": 10,
        "phrase": 27,
    }
    assert bad == []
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
    assert Counter(c.op for c in cmds) == {
        "repeal": 15,
        "amend": 13,
        "insert": 1,
        "phrase": 10,  # 4 "Bỏ cụm từ ..." sentences
    }
    assert bad == []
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
        (("32", "1", "b"), None),  # per emission-inspection law: no fixed day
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


def _decree_100_article_6() -> Consolidation:
    base = flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))
    [a123] = parse([_lines("123-2021-ND-CP/article2.txt")])
    a168 = parse([_lines("168-2024-ND-CP/articles52-55.txt")])[0]
    c123, _ = amendment_commands("123/2021/NĐ-CP", a123)
    c168, _ = amendment_commands("168/2024/NĐ-CP", a168)
    events = [
        Event(date(2022, 1, 1), tuple(c123)),
        Event(date(2025, 1, 1), tuple(c168)),
    ]
    return consolidate(base, date(2020, 1, 1), date(2026, 5, 15), events)


# Roadmap §13 M2 done-when: one Article retrievable at 3 different dates.
def test_article_6_of_decree_100_at_three_dates() -> None:
    cons = _decree_100_article_6()
    art = f"{D100}#D6"
    original = article_text(cons, art, date(2021, 6, 1))
    amended = article_text(cons, art, date(2023, 6, 1))
    assert original and amended and original != amended
    # 123/2021 rewrote clause 5 into a list of points and added points n, o to clause 3
    assert "\na) Đi ngược chiều" not in original.split("\n5. ")[1].split("\n6. ")[0]
    assert "\na) Đi ngược chiều của đường một chiều" in amended
    k3 = amended.split("\n3. ")[1].split("\n4. ")[0]
    assert k3.index("\nm) ") < k3.index("\nn) ") < k3.index("\no) ")
    # 123/2021 repealed points i, k of clause 2
    assert as_of(cons, f"{D100}#D6.K2.i", date(2021, 6, 1)) is not None
    assert as_of(cons, f"{D100}#D6.K2.i", date(2023, 6, 1)) is None
    # 168/2024 Art. 52 repealed Article 6 from 2025-01-01
    assert article_text(cons, art, date(2025, 6, 1)) is None
    assert as_of(cons, f"{D100}#D6.K5.a", date(2024, 12, 31)) is not None


def test_versions_never_overlap() -> None:
    cons = _decree_100_article_6()
    by_pid: dict[str, list[Version]] = {}
    for v in cons.versions:
        by_pid.setdefault(v.provision_id, []).append(v)
    for vs in by_pid.values():
        vs.sort(key=lambda v: v.valid_from)
        for a, b in itertools.pairwise(vs):
            assert a.valid_to is not None and a.valid_to <= b.valid_from
        assert all(v.valid_to is None or v.valid_from < v.valid_to for v in vs)


def test_staged_start_applies_to_subtree() -> None:
    base = flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))
    cons = consolidate(
        base, date(2020, 1, 1), None, [], staged=[(("6", "3", None), date(2021, 1, 1))]
    )
    assert as_of(cons, f"{D100}#D6.K3.a", date(2020, 6, 1)) is None
    assert as_of(cons, f"{D100}#D6.K3.a", date(2021, 6, 1)) is not None
    assert as_of(cons, f"{D100}#D6.K2.a", date(2020, 6, 1)) is not None


def test_quoted_text_must_match_targets() -> None:
    # 123/2021 Art. 2 cl. 26 point k reads "Sửa đổi l khoản 5 Điều 74" ("điểm"
    # missing): the target parses as the whole clause 5 but the quote is point l.
    base = flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))
    typo = Command("amend", (("6", "5", None),), "", "l) Văn bản mới;", "x#D2.K26.k")
    cons = consolidate(base, date(2020, 1, 1), None, [Event(date(2022, 1, 1), (typo,))])
    [problem] = cons.problems
    assert problem.reason.startswith("quoted text does not match")
    assert as_of(cons, f"{D100}#D6.K5", date(2023, 1, 1)) is not None  # untouched


def test_bare_labels_continue_lists() -> None:
    # real phrasings from Decree 336/2025 Art. 25 (incl. its "đ đ" typo)
    assert parse_targets("Điều 13, 14, 15")[0] == [
        (x, None, None) for x in ("13", "14", "15")
    ]
    assert parse_targets("khoản 9, 10 Điều 12")[0] == [
        ("12", "9", None),
        ("12", "10", None),
    ]
    assert parse_targets("điểm a, b, đ đ, e, g, h, k và điểm l khoản 11 Điều 28")[
        0
    ] == [("28", "11", x) for x in "abđeghkl"]
    assert parse_targets("điểm b khoản 1 Điều 5, 10 ngày")[0] == [("5", "1", "b")]


def test_repeal_with_phrase_part_applies_both() -> None:
    [art] = parse(
        [
            [
                "Điều 25. Bãi bỏ một số điều, khoản, điểm của Nghị định số 100/2019/NĐ-CP",
                (
                    "7. Bãi bỏ điểm b khoản 8 Điều 74; cụm từ “điểm a khoản 2 Điều 16” "
                    "quy định tại khoản 3a Điều 74."
                ),
            ]
        ]
    )
    cmds, bad = amendment_commands("336/2025/NĐ-CP", art)
    assert bad == []
    assert [(c.op, c.targets, c.part, c.block) for c in cmds] == [
        ("repeal", (("74", "8", "b"),), "", ""),
        ("phrase", (("74", "3a", None),), "điểm a khoản 2 Điều 16", ""),
    ]


@pytest.mark.parametrize(
    ("text", "edits"),
    [
        (  # 123/2021 Art. 2 cl. 34(m): a fine bracket changes
            (
                "Thay cụm từ “300.000 đồng đến 400.000 đồng” bằng cụm từ “800.000 đồng "
                "đến 1.000.000 đồng” tại tên khoản 2 Điều 17, khoản 1 Điều 19;"
            ),
            [
                (
                    (("17", "2", None), ("19", "1", None)),
                    "300.000 đồng đến 400.000 đồng",
                    "800.000 đồng đến 1.000.000 đồng",
                )
            ],
        ),
        (  # 168/2024 Art. 52 cl. 9(d): one Article named at the very end
            (
                "Bỏ cụm từ “Điều 9, Điều 10, Điều 11,” tại điểm đ khoản 3, cụm từ "
                "“Điểm a khoản 1,” tại điểm g khoản 4 Điều 74."
            ),
            [
                ((("74", "3", "đ"),), "Điều 9, Điều 10, Điều 11,", ""),
                ((("74", "4", "g"),), "Điểm a khoản 1,", ""),
            ],
        ),
        (  # 123/2021 Art. 2 cl. 33(a)
            (
                "Bổ sung cụm từ “khoản 4a,” vào trước cụm từ “khoản 5” tại điểm d "
                "khoản 2 Điều 74;"
            ),
            [((("74", "2", "d"),), "khoản 5", "khoản 4a, khoản 5")],
        ),
    ],
)
def test_parse_phrases(
    text: str, edits: list[tuple[tuple[Target, ...], str, str]]
) -> None:
    assert [(c.targets, c.part, c.block) for c in parse_phrases("x", text)] == edits


def test_phrase_edit_changes_fine_and_reports_missing_phrase() -> None:
    base = flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))
    k1 = next(p for p in base if p.id == f"{D100}#D6.K1")
    old = k1.text.split(" đối với")[0].removeprefix("Phạt tiền từ ")
    swap = Command("phrase", (("6", "1", None),), old, "1 đồng đến 2 đồng", "x#1")
    gone = Command("phrase", (("6", "1", None),), "không có cụm này", "", "x#2")
    cons = consolidate(
        base, date(2020, 1, 1), None, [Event(date(2022, 1, 1), (swap, gone))]
    )
    before = as_of(cons, f"{D100}#D6.K1", date(2021, 1, 1))
    after = as_of(cons, f"{D100}#D6.K1", date(2023, 1, 1))
    assert before and old in before.content
    assert after and after.content.startswith("Phạt tiền từ 1 đồng đến 2 đồng")
    assert after.amended_by == "x#1"
    [problem] = cons.problems
    assert problem.reason.startswith("phrase not found")


def test_amendments_only_document_repeals_but_is_not_consolidated() -> None:
    d336 = "336/2025/NĐ-CP"
    parsed = {
        D100: parse([_lines("100-2019-ND-CP/article6.txt")])
        + parse(
            [
                [
                    "Điều 84. Hiệu lực thi hành",
                    "Nghị định này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2020.",
                ]
            ]
        ),
        d336: parse(
            [
                [
                    "Điều 25. Bãi bỏ một số điều, khoản, điểm của Nghị định số 100/2019/NĐ-CP",
                    "1. Bãi bỏ điểm a, b khoản 2 Điều 6.",
                    "Điều 26. Hiệu lực thi hành",
                    "1. Nghị định này có hiệu lực thi hành từ ngày 01 tháng 3 năm 2026.",
                ]
            ]
        ),
    }
    results, _ = run(parsed, {D100: date(2026, 5, 15)}, frozenset({d336}))
    assert set(results) == {D100}
    cons = results[D100]
    assert as_of(cons, f"{D100}#D6.K2.a", date(2026, 2, 28)) is not None
    assert as_of(cons, f"{D100}#D6.K2.a", date(2026, 3, 1)) is None
    assert as_of(cons, f"{D100}#D6.K2.c", date(2026, 3, 1)) is not None


def test_topic_exception_in_effective_date_is_flagged() -> None:
    # Law 15/2012 Art. 141(1), found by the M2 spot check (record #28)
    [art] = parse(
        [
            [
                "Điều 141. Hiệu lực thi hành",
                (
                    "1. Luật này có hiệu lực thi hành từ ngày 01 tháng 7 năm 2013, trừ "
                    "các quy định liên quan đến việc áp dụng các biện pháp xử lý hành "
                    "chính do Tòa án nhân dân xem xét, quyết định thì có hiệu lực kể "
                    "từ ngày 01 tháng 01 năm 2014."
                ),
            ]
        ]
    )
    start, staged, unparsed = effective_dates(art)
    assert start == date(2013, 7, 1) and staged == []
    assert len(unparsed) == 1 and "Tòa án" in unparsed[0]
    # an exception that names a clause of this Article is not flagged
    [law35] = parse(
        [
            [
                "Điều 85. Hiệu lực thi hành",
                (
                    "1. Luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2025, "
                    "trừ trường hợp quy định tại khoản 2 Điều này."
                ),
            ]
        ]
    )
    assert effective_dates(law35)[2] == []


# --- Codex review of the M2 branch: one regression test per confirmed finding ---


def _base() -> list:  # type: ignore[type-arg]
    return flatten(D100, parse([_lines("100-2019-ND-CP/article6.txt")]))


def test_provision_without_fixed_start_is_never_in_force() -> None:
    cons = consolidate(_base(), date(2020, 1, 1), None, [], [(("6", "3", None), None)])
    assert as_of(cons, f"{D100}#D6.K3.a", date(2030, 1, 1)) is None
    assert as_of(cons, f"{D100}#D6.K2.a", date(2030, 1, 1)) is not None


def test_article_text_shows_units_staged_before_their_article() -> None:
    # the document starts 2021-01-01; point a of clause 2 alone from 2020-06-01
    cons = consolidate(
        _base(), date(2021, 1, 1), None, [], [(("6", "2", "a"), date(2020, 6, 1))]
    )
    text = article_text(cons, f"{D100}#D6", date(2020, 7, 1))
    assert text is not None and text.startswith("Điều 6. Xử phạt")
    assert "\na) " in text and "\nb) " not in text
    assert article_text(cons, f"{D100}#D6", date(2020, 1, 1)) is None


def test_same_day_edits_leave_one_version() -> None:
    k1 = next(p for p in _base() if p.id == f"{D100}#D6.K1")
    old = k1.text.split(" đối với")[0].removeprefix("Phạt tiền từ ")
    a = Command("phrase", (("6", "1", None),), old, "1 đồng đến 2 đồng", "x#1")
    b = Command("phrase", (("6", "1", None),), "1 đồng", "3 đồng", "x#2")
    cons = consolidate(
        _base(), date(2020, 1, 1), None, [Event(date(2022, 1, 1), (a, b))]
    )
    vs = [v for v in cons.versions if v.provision_id == f"{D100}#D6.K1"]
    assert len(vs) == 2 and all(
        v.valid_to is None or v.valid_from < v.valid_to for v in vs
    )
    assert (
        vs[-1].content.startswith("Phạt tiền từ 3 đồng") and vs[-1].amended_by == "x#2"
    )


def test_insert_into_missing_clause_is_reported() -> None:
    ins = Command("insert", (("6", "99", "z"),), "", "c) Điểm mới;", "x#1")
    cons = consolidate(
        _base(), date(2020, 1, 1), None, [Event(date(2022, 1, 1), (ins,))]
    )
    [problem] = cons.problems
    assert problem.reason.startswith("parent not in force")
    assert f"{D100}#D6.K99.c" not in cons.provisions


def test_phrase_missing_in_one_target_is_reported_for_that_target() -> None:
    k1 = next(p for p in _base() if p.id == f"{D100}#D6.K1")
    old = k1.text.split(" đối với")[0].removeprefix("Phạt tiền từ ")
    cmd = Command("phrase", (("6", "1", None), ("6", "2", None)), old, "9 đồng", "x#1")
    cons = consolidate(
        _base(), date(2020, 1, 1), None, [Event(date(2022, 1, 1), (cmd,))]
    )
    after = as_of(cons, f"{D100}#D6.K1", date(2023, 1, 1))
    assert after and "9 đồng" in after.content
    [problem] = cons.problems
    assert problem.reason == "phrase not found in 100/2019/NĐ-CP#D6.K2"
