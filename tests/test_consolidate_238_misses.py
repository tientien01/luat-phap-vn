"""Regression tests: 238/2026 commands on 168/2024 that consolidation missed.

Fixtures are verbatim excerpts: 238/2026 Arts. 12(2), 17(2), 19(8, 16), 20(1)
from data/raw/238-2026-ND-CP.docx; the 168/2024 units they target from its
source text (Arts. 41(4)(k, l), 47(3)(h), 50(3)(a), 55).
"""

from datetime import date
from pathlib import Path

from luatgt.ingest.consolidate import (
    Consolidation,
    amendment_commands,
    article_text,
    as_of,
    run,
)
from luatgt.ingest.parse import Article, parse

FIXTURES = Path(__file__).resolve().parent / "fixtures"
D168 = "168/2024/NĐ-CP"
D238 = "238/2026/NĐ-CP"
BEFORE, EFFECTIVE = date(2026, 8, 14), date(2026, 8, 15)


def _articles(file: str) -> list[Article]:
    lines = (FIXTURES / file).read_text(encoding="utf-8").splitlines()
    return parse([lines])


def _run(base: list[Article]) -> Consolidation:
    base = base + [
        a for a in _articles("168-2024-ND-CP/articles52-55.txt") if a.number == 53
    ]
    parsed = {D168: base, D238: _articles("m4/238-2026-ND-CP-misses.txt")}
    results, _ = run(parsed, {}, amends={D238: D168})
    return results[D168]


def _text(cons: Consolidation, pid: str, when: date) -> str | None:
    v = as_of(cons, f"{D168}#{pid}", when)
    return None if v is None else v.content


def test_phrase_inserts_pair_each_phrase_with_its_own_anchor() -> None:
    # 238/2026 Art. 19 cl. 8: one phrase "vào trước" one anchor, another
    # "vào sau" another; four quoted phrases used to read as four removals.
    [article] = [a for a in _articles("m4/238-2026-ND-CP-misses.txt") if a.number == 19]
    commands, unparsed = amendment_commands(D238, article)

    assert unparsed == []
    new = (
        "Điều 20 (điểm l khoản 5, điểm đ khoản 6), Điều 21 (điểm b khoản 3,"
        " điểm c khoản 5),"
    )
    k8 = [
        (c.op, c.targets, c.part, c.block) for c in commands if c.source.endswith("K8")
    ]
    assert k8 == [
        ("phrase", (("47", "3", "h"),), "Điều 29", f"{new} Điều 29"),
        ("phrase", (("47", "3", "h"),), "điểm n khoản 7", "điểm n khoản 7 ; khoản 9a"),
    ]


def test_run_applies_the_missed_commands_from_the_effective_date() -> None:
    cons = _run(_articles("m4/168-2024-ND-CP-targets.txt"))
    assert [p for p in cons.problems if p.source.startswith(D238)] == []

    # Art. 19 cl. 8: two phrases added to Art. 47 cl. 3(h), anchors kept
    old_h = _text(cons, "D47.K3.h", BEFORE)
    assert old_h is not None
    assert _text(cons, "D47.K3.h", EFFECTIVE) == old_h.replace(
        "quy định tại Điều 29",
        "quy định tại Điều 20 (điểm l khoản 5, điểm đ khoản 6), Điều 21"
        " (điểm b khoản 3, điểm c khoản 5), Điều 29",
    ).replace("điểm n khoản 7)", "điểm n khoản 7; khoản 9a)")

    # Art. 12 cl. 2: new point k1, read between k and l
    k1 = (
        "Điểm a, điểm b khoản 3; điểm b, điểm c, điểm d, điểm h khoản 7;"
        " điểm a, điểm c, điểm d khoản 8 Điều 32;"
    )
    assert _text(cons, "D41.K4.k1", BEFORE) is None
    assert _text(cons, "D41.K4.k1", EFFECTIVE) == k1
    rendered = article_text(cons, f"{D168}#D41", EFFECTIVE)
    assert rendered is not None
    assert rendered.index("Điểm b khoản 3 Điều 20") < rendered.index(k1)
    assert rendered.index(k1) < rendered.index("Khoản 1, khoản 2 Điều 33")

    # Art. 17 cl. 2: only the second paragraph of Art. 50 cl. 3(a) changes
    old_a = _text(cons, "D50.K3.a", BEFORE)
    assert old_a is not None
    first = old_a[: old_a.index(" Trường hợp Chủ tịch")]
    assert _text(cons, "D50.K3.a", EFFECTIVE) == (
        f"{first} Trường hợp Chủ tịch Ủy ban nhân dân cấp xã, Chủ tịch Ủy ban nhân"
        " dân cấp tỉnh ra quyết định xử phạt vi phạm hành chính đối với hành vi vi"
        " phạm có trừ điểm giấy phép lái xe thì Trưởng phòng Cảnh sát giao thông"
        " Công an cấp tỉnh có trách nhiệm cập nhật dữ liệu trừ điểm giấy phép lái"
        " xe vào Cơ sở dữ liệu về xử lý vi phạm hành chính về trật tự, an toàn"
        " giao thông đường bộ;"
    )

    # Art. 19 cl. 16: "trung ương" removed though 168/2024 writes "Trung ương"
    old_55 = _text(cons, "D55", BEFORE)
    assert old_55 is not None and "thành phố trực thuộc Trung ương và" in old_55
    assert _text(cons, "D55", EFFECTIVE) == old_55.replace(" trực thuộc Trung ương", "")


def test_paragraph_edit_without_known_paragraphs_is_reported_not_guessed() -> None:
    # A paragraph number means nothing when the source paragraphs are unknown
    # (or the text changed since): report it rather than replace a wrong span.
    base = _articles("m4/168-2024-ND-CP-targets.txt")
    for a in base:
        if a.number == 50:
            a.clauses[0].points[0].paragraphs = []
    cons = _run(base)

    assert [p.source for p in cons.problems] == [f"{D238}#D17.K2"]
    assert _text(cons, "D50.K3.a", EFFECTIVE) == _text(cons, "D50.K3.a", BEFORE)
