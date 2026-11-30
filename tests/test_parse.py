"""Parser tests on real Decree 168/2024/NĐ-CP excerpts (SPEC §13 M1 done-when)."""

import shutil
from pathlib import Path

import pytest

from luatgt.ingest.fetch import load_manifest
from luatgt.ingest.parse import (
    POINT_ORDER,
    Article,
    Clause,
    Point,
    _quote_delta,
    check_structure,
    parse,
)
from luatgt.ingest.text import _NOISE, normalize

REPO = Path(__file__).resolve().parents[1]
FIX = REPO / "tests/fixtures/168-2024-ND-CP"


def _lines(name: str) -> list[str]:
    return (FIX / name).read_text(encoding="utf-8").splitlines()


def _labels(clause: Clause) -> str:
    return "".join(p.label for p in clause.points)


def test_start_skips_preamble_and_builds_tree() -> None:
    arts = parse([_lines("start.txt")])
    assert [a.number for a in arts] == [1, 2, 3]
    assert arts[0].chapter == "I" and arts[0].title == "Phạm vi điều chỉnh"
    assert [c.number for c in arts[1].clauses] == [1, 2, 3, 4, 5]
    assert _labels(arts[1].clauses[1]) == "abcdđegh"  # includes đ
    assert _labels(arts[2].clauses[2]) == POINT_ORDER[: POINT_ORDER.index("t") + 1]
    # unnumbered paragraphs continue the open point
    a, b = arts[2].clauses[3].points
    assert "Người có thẩm quyền ra quyết định" in a.text
    assert "Trường hợp người có thẩm quyền tạm giữ" in b.text
    assert check_structure(arts) == []


def test_article_continues_across_parts_without_header_noise() -> None:
    [art] = parse([_lines("boundary_part1.txt"), _lines("boundary_part2.txt")])
    assert art.number == 39
    assert [c.number for c in art.clauses] == list(range(1, 11))
    # excerpt starts at Article 39, so only clause/point checks apply
    assert [p for p in check_structure([art]) if not p.startswith("Articles")] == []
    texts = [art.text] + [c.text for c in art.clauses]
    texts += [p.text for c in art.clauses for p in c.points]
    assert not any(
        "VĂN BẢN QUY PHẠM PHÁP LUẬT" in t or "Nghị định số 168" in t for t in texts
    )


def test_article46_auto_numbered_clause_is_kept() -> None:
    [art] = parse([_lines("article46.txt")])
    assert [c.number for c in art.clauses] == [1, 2]
    assert art.clauses[0].text.startswith("Các chức danh")


def test_quoted_amendment_text_is_not_structure() -> None:
    arts = parse([_lines("articles52-55.txt")])
    assert [a.number for a in arts] == [52, 53, 54, 55]
    art52 = arts[0]
    assert [c.number for c in art52.clauses] == list(range(1, 10))
    # clause 3 quotes points a) and b) of Decree 100/2019; b) has no own quote mark
    assert art52.clauses[2].points == []
    assert "b) Thực hiện hành vi vi phạm" in art52.clauses[2].text
    assert _labels(art52.clauses[1]) == "ab"
    assert _labels(art52.clauses[7]) == POINT_ORDER[: POINT_ORDER.index("p") + 1]
    art55 = arts[3]
    assert art55.clauses == [] and art55.text.startswith("Các Bộ trưởng")


def test_quote_delta_ignores_stray_straight_close() -> None:
    assert _quote_delta('"d) Chở thiết bị;') == 1
    assert _quote_delta('đ) Vận chuyển hàng.";') == -1
    assert _quote_delta('Bỏ cụm từ "camera" tại điểm p') == 0
    assert _quote_delta("“2a. Hình thức”.") == 0


def test_check_structure_reports_gaps_and_order() -> None:
    arts = [
        Article(
            1, "", None, None, clauses=[Clause(1, "", [Point("a", ""), Point("e", "")])]
        ),
        Article(3, "", None, None, clauses=[Clause(2, "")]),
    ]
    problems = check_structure(arts)
    assert any("Articles not contiguous" in p for p in problems)
    assert any("Article 3: clauses not contiguous" in p for p in problems)
    assert any("Article 1 clause 1: points out of order: ae" in p for p in problems)


def test_normalize_and_noise() -> None:
    assert normalize("\ufeff  5.\xa0Phạt  tiền ") == "5. Phạt tiền"
    assert _NOISE.match("(Xem tiếp Công báo số 77 + 78)")
    assert not _NOISE.match("1. Nghị định này quy định về:")


@pytest.mark.skipif(
    not (REPO / "data/raw/168-2024-ND-CP_part1.doc").exists()
    or (
        shutil.which("soffice") is None
        and not Path("C:/Program Files/LibreOffice").exists()
    ),
    reason="needs data/raw (gitignored) and LibreOffice",
)
def test_whole_decree_168_parses() -> None:
    from luatgt.ingest.text import document_lines

    doc = next(
        d for d in load_manifest(REPO / "data/sources.yaml") if d.id == "168/2024/NĐ-CP"
    )
    arts = parse(document_lines(doc, REPO))
    assert [a.number for a in arts] == list(range(1, 56))
    assert check_structure(arts) == []
    assert arts[-1].text.startswith("Các Bộ trưởng")
    assert "Trần Hồng Hà" not in arts[-1].text  # signature block dropped
