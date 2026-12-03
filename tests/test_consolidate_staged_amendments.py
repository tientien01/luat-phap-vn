"""Staged dates an amendment writes into the amended decree (Lead tests).

238/2026 Art. 18 adds 168/2024 Art. 53(3), (4): camera penalties start on
2028-01-01 and 2029-01-01, not on 238/2026's own date 2026-08-15
(SPEC corpus.md, staged effective dates table).
"""

from datetime import date
from pathlib import Path

from luatgt.ingest.consolidate import Consolidation, as_of, run
from luatgt.ingest.parse import Article, parse

FIXTURES = Path(__file__).resolve().parent / "fixtures"
D168 = "168/2024/NĐ-CP"
D238 = "238/2026/NĐ-CP"


def _excerpt(file: str, *numbers: int) -> list[Article]:
    lines = (FIXTURES / file).read_text(encoding="utf-8").splitlines()
    articles = {a.number: a for a in parse([lines])}
    return [articles[n] for n in numbers]


def _consolidate() -> Consolidation:
    # minimal 168/2024 Art. 20 cl. 5 (points k-m); the real Art. 53
    base = parse(
        [
            [
                "Điều 20. Xử phạt người điều khiển xe ô tô kinh doanh vận tải",
                (
                    "5. Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với một "
                    "trong các hành vi vi phạm sau đây:"
                ),
                "k) Hành vi k cũ;",
                "l) Hành vi l cũ;",
                "m) Hành vi m cũ.",
            ]
        ]
    )
    base += _excerpt("168-2024-ND-CP/articles52-55.txt", 53)
    amending = _excerpt("m4-staged/238-2026-ND-CP.txt", 7, 18, 20)
    results, _ = run({D168: base, D238: amending}, {}, amends={D238: D168})
    return results[D168]


def test_inserted_point_starts_on_its_staged_date() -> None:
    # 53(4): point n cl. 5 Art. 20 (cabin camera) from 2029-01-01
    cons = _consolidate()
    point_n = f"{D168}#D20.K5.n"
    assert as_of(cons, point_n, date(2026, 8, 15)) is None
    assert as_of(cons, point_n, date(2028, 12, 31)) is None
    assert as_of(cons, point_n, date(2029, 1, 1)) is not None


def test_staged_clauses_are_added_on_the_amendment_date() -> None:
    cons = _consolidate()
    for clause in ("3", "4"):
        pid = f"{D168}#D53.K{clause}"
        assert as_of(cons, pid, date(2026, 8, 14)) is None
        assert as_of(cons, pid, date(2026, 8, 15)) is not None


def test_command_with_mixed_start_dates_is_split_by_date() -> None:
    # 238/2026 Art. 7 cl. 1(c) amends points l (staged 2028) and m (not) at once
    cons = _consolidate()
    point_l, point_m = f"{D168}#D20.K5.l", f"{D168}#D20.K5.m"
    old_l = as_of(cons, point_l, date(2027, 12, 31))
    new_l = as_of(cons, point_l, date(2028, 1, 1))
    new_m = as_of(cons, point_m, date(2026, 8, 15))
    assert old_l is not None and old_l.content == "Hành vi l cũ;"
    assert new_l is not None and new_l.amended_by == f"{D238}#D7.K1.c"
    assert new_m is not None and new_m.amended_by == f"{D238}#D7.K1.c"
    assert not [p for p in cons.problems if p.reason.startswith("partly staged")]
