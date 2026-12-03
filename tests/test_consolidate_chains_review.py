"""Regression tests for the accepted M4 step 1 review findings."""

from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import Consolidation, Unparsed, article_text, as_of, run
from luatgt.ingest.fetch import ManifestError, load_manifest
from luatgt.ingest.parse import Article, parse

FIXTURES = Path(__file__).resolve().parent / "fixtures"
D168 = "168/2024/NĐ-CP"
D238 = "238/2026/NĐ-CP"
EFFECTIVE = date(2026, 8, 15)

OLD_POINT_L = "Không lắp thiết bị ghi nhận hình ảnh người lái xe theo quy định;"
BASE_ARTICLE_20 = f"""\
Điều 20. Xử phạt vi phạm về vận tải đường bộ
5. Phạt tiền đối với một trong các hành vi vi phạm sau đây:
k) Không có danh sách hành khách theo quy định;
l) {OLD_POINT_L}
m) Không có hợp đồng vận tải theo quy định.
"""
ARTICLE_6_TITLE = "Điều 6. Xử phạt người điều khiển xe ô tô"
ARTICLE_6_CLAUSE_3 = """\
3. Phạt tiền đối với một trong các hành vi vi phạm sau đây:
m) Không sử dụng thiết bị an toàn phù hợp khi chở trẻ em dưới 10 tuổi;
"""


def _parse(text: str) -> list[Article]:
    return parse([text.strip().splitlines()])


def _excerpt(path: str, number: int) -> Article:
    articles = _parse((FIXTURES / path).read_text(encoding="utf-8"))
    return next(article for article in articles if article.number == number)


def _consolidate(
    base: str, amendments: list[Article]
) -> tuple[Consolidation, list[Unparsed]]:
    parsed = {
        D168: [*_parse(base), _excerpt("168-2024-ND-CP/articles52-55.txt", 53)],
        D238: [*amendments, _excerpt("m4/238-2026-ND-CP.txt", 20)],
    }
    results, problems = run(parsed, {}, amends={D238: D168})
    return results[D168], problems


def test_split_one_amending_command_by_staged_start() -> None:
    # Source: review finding 1, corpus §3.1, and 238/2026 Arts. 7(1)(c), 18, and 20.
    amendments = _parse(
        (FIXTURES / "m4/238-2026-articles7-18.txt").read_text(encoding="utf-8")
    )
    consolidation, problems = _consolidate(BASE_ARTICLE_20, amendments)

    point_m = as_of(consolidation, f"{D168}#D20.K5.m", EFFECTIVE)
    assert point_m is not None and "hợp đồng điện tử" in point_m.content, (
        "point m should have its amended text on 2026-08-15"
    )
    point_l_id = f"{D168}#D20.K5.l"
    old_l = as_of(consolidation, point_l_id, date(2027, 12, 31))
    assert old_l is not None and old_l.content == OLD_POINT_L, (
        "point l should retain its original text through 2027-12-31"
    )
    new_l = as_of(consolidation, point_l_id, date(2028, 1, 1))
    assert new_l is not None and new_l.content.startswith(
        "Điều khiển xe kinh doanh vận tải hành khách, xe vận tải nội bộ"
    )
    assert not any(p.reason.startswith("partly staged amendment") for p in problems)


def test_staged_start_survives_line_break_inside_quoted_clause() -> None:
    # Source: review finding 2, corpus §3.1, and 238/2026 Arts. 7(1)(d) and 18.
    text = (FIXTURES / "m4/238-2026-articles7-18.txt").read_text(encoding="utf-8")
    start = "có hiệu lực thi hành từ ngày 01 tháng 01 năm 2029"
    before, after = text.split(f" {start}")
    amendments = _parse(f"{before}\n{start}{after}")
    consolidation, _ = _consolidate(BASE_ARTICLE_20, amendments)

    point_id = f"{D168}#D20.K5.n"
    assert as_of(consolidation, point_id, date(2028, 12, 31)) is None, (
        "point n should be absent through 2028-12-31"
    )
    point = as_of(consolidation, point_id, date(2029, 1, 1))
    assert point is not None
    assert "thiết bị ghi nhận hình ảnh khoang chở khách" in point.content


def test_staged_sentence_in_amendment_to_other_article_moves_nothing() -> None:
    # Source: review finding 3, 168/2024 Art. 53, and 238/2026 Arts. 2 and 20.
    base = f"""\
{ARTICLE_6_TITLE}
1. Phạt tiền đối với hành vi vi phạm quy tắc giao thông.
{ARTICLE_6_CLAUSE_3}
"""
    unrelated_quote = _parse(
        """\
Điều 1. Sửa đổi, bổ sung khoản 1 Điều 6
"1. Quy định tại điểm m khoản 3 Điều 6 của Nghị định này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2029.".
"""
    )
    amendments = [*unrelated_quote, _excerpt("m4/238-2026-ND-CP.txt", 2)]
    consolidation, _ = _consolidate(base, amendments)

    point = as_of(consolidation, f"{D168}#D6.K3.m", EFFECTIVE)
    assert point is not None and point.content.startswith("Chở trẻ em dưới 10 tuổi"), (
        "point m should have its amended text on 2026-08-15"
    )


def test_insert_before_missing_clause_reports_problem_without_adding_clause() -> None:
    # Source: review finding 4 and the insert-before command in 238/2026 Art. 2(1).
    # The Lead ruling follows the application-problem contract in test_consolidate.py.
    base = f"{ARTICLE_6_TITLE}\n{ARTICLE_6_CLAUSE_3}"
    amendment = _excerpt("m4/238-2026-ND-CP.txt", 2)
    amendment.clauses = amendment.clauses[:1]
    baseline, _ = _consolidate(base, [])
    consolidation, _ = _consolidate(base, [amendment])

    assert f"{D168}#D6.K1a" not in consolidation.provisions, (
        "clause 1a should be absent when its anchor clause 1 is missing"
    )
    assert article_text(consolidation, f"{D168}#D6", EFFECTIVE) is not None
    assert any(
        problem.source == f"{D238}#D2.K1" and problem not in baseline.problems
        for problem in consolidation.problems
    ), "the insert-before command should report a problem for the missing clause 1"


def test_article_title_alone_repeals_article_on_effective_date() -> None:
    # Source: review finding 5 and the effective date in 238/2026 Art. 20.
    base = f"{ARTICLE_6_TITLE}\n{ARTICLE_6_CLAUSE_3}"
    consolidation, _ = _consolidate(base, _parse("Điều 1. Bãi bỏ Điều 6"))

    article_id = f"{D168}#D6"
    assert article_text(consolidation, article_id, date(2026, 8, 14)) is not None
    assert article_text(consolidation, article_id, EFFECTIVE) is None, (
        "article 6 should be out of force on the amending decree's effective date"
    )


@pytest.mark.parametrize("amends", ["[]", "{}"], ids=["list", "mapping"])
def test_manifest_rejects_non_string_amends_with_manifest_error(
    tmp_path: Path, amends: str
) -> None:
    # Source: review finding 6 and the M4 step 1 Document.amends manifest contract.
    path = tmp_path / "sources.yaml"
    path.write_text(
        f"""\
- id: "{D238}"
  amends: {amends}
  source_url: "https://example.invalid/decree-238"
  files:
    - path: "raw/238.docx"
      sha256: "{"a" * 64}"
  downloaded_at: 2026-12-03
  verified_validity_from: 2026-08-15
""",
        encoding="utf-8",
    )

    with pytest.raises(ManifestError):
        load_manifest(path)
