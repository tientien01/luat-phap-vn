"""Parser tests on real Decree 168/2024/NĐ-CP excerpts (SPEC §13 M1 done-when)."""

import shutil
from pathlib import Path

import docx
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
from luatgt.ingest.text import (
    _NOISE,
    _auto_numbered,
    _docx_paragraphs,
    normalize,
    strip_continued_header,
)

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
    assert check_structure(arts, doc.articles) == []
    assert arts[-1].text.startswith("Các Bộ trưởng")
    assert "Trần Hồng Hà" not in arts[-1].text  # signature block dropped


def test_wrapped_article_title_joins_lowercase_continuation() -> None:
    art52, *_, art55 = parse([_lines("articles52-55.txt")])
    assert "ngày 30 tháng 12 năm 2019" in art52.title
    assert art52.text == ""
    assert art55.title == "Trách nhiệm thi hành"  # uppercase body stays body
    assert art55.text.startswith("Các Bộ trưởng")


def test_later_part_prose_continues_open_point() -> None:
    first = ["Điều 1. Tiêu đề", "1. Khoản một:", "a) Điểm a bắt đầu"]
    later = ["và kết thúc ở phần sau;", "2. Khoản hai."]
    [art] = parse([first, later])
    assert art.clauses[0].points[0].text == "Điểm a bắt đầu và kết thúc ở phần sau;"
    assert [c.number for c in art.clauses] == [1, 2]


def test_strip_continued_header() -> None:
    head = ["VĂN BẢN QUY PHẠM PHÁP LUẬT", "CHÍNH PHỦ", "Nghị định số 1/2024/NĐ-CP"]
    lines = [*head, "(Tiếp theo Công báo số 75 + 76)", "và phần còn lại;"]
    assert strip_continued_header(lines, Path("x")) == ["và phần còn lại;"]
    with pytest.raises(ValueError, match="marker"):
        strip_continued_header(head, Path("x"))


def test_empty_or_short_parse_is_a_problem() -> None:
    assert check_structure([]) == ["No articles parsed"]
    arts = [Article(1, "", None, None), Article(2, "", None, None)]
    assert check_structure(arts, expected=2) == []
    assert check_structure(arts, expected=3) == ["Parsed 2 articles, expected 3"]


def test_style_inherited_numbering_fails_loudly(tmp_path: Path) -> None:
    d = docx.Document()
    plain = d.add_paragraph("Điều 1. Tiêu đề")
    numbered = d.add_paragraph("Các chức danh có thẩm quyền", style="List Number")
    assert not _auto_numbered(plain) and _auto_numbered(numbered)
    path = tmp_path / "numbered.docx"
    d.save(str(path))
    with pytest.raises(ValueError, match="auto-numbered"):
        _docx_paragraphs(path)


def test_cli_prints_vietnamese_on_a_cp1252_console(tmp_path: Path) -> None:
    """Windows consoles and pipes default to cp1252; the CLI must not crash."""
    import os
    import subprocess
    import sys

    (tmp_path / "data/raw").mkdir(parents=True)
    d = docx.Document()
    d.add_paragraph("Điều 1. Phạm vi")
    d.add_paragraph("1. Đường bộ.")
    d.save(str(tmp_path / "data/raw/x.docx"))
    (tmp_path / "data/sources.yaml").write_text(
        """
- id: "1/2024/NĐ-CP"
  source_url: "https://example.invalid"
  articles: 1
  files:
    - path: "data/raw/x.docx"
      sha256: "{}"
  downloaded_at: 2026-12-01
  verified_validity_from: null
""".format("0" * 64),
        encoding="utf-8",
    )
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    run = subprocess.run(
        [sys.executable, "-m", "luatgt.ingest.parse"],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
    )
    assert run.returncode == 0, run.stderr.decode("utf-8", "replace")
    assert "1/2024/NĐ-CP: 1 articles" in run.stdout.decode("utf-8")
