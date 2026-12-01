"""§5.4 checks, manual review items and the coverage report, on fixtures."""

from datetime import date
from pathlib import Path

from luatgt.ingest.consolidate import Consolidation, Version, doc_slug
from luatgt.ingest.parse import Article, parse
from luatgt.ingest.references import Reference
from luatgt.ingest.validate import reference_cycles, temporal_problems, validate

FIX = Path(__file__).resolve().parent / "fixtures"
D100, D123 = "100/2019/NĐ-CP", "123/2021/NĐ-CP"


def _lines(rel: str) -> list[str]:
    return (FIX / rel).read_text(encoding="utf-8").splitlines()


def _v(pid: str, start: date, end: date | None) -> Version:
    return Version(pid, "", "x", start, end, None)


def test_temporal_problems_find_overlap_gap_and_empty() -> None:
    d = date
    cons = Consolidation(
        {},
        [
            _v("A", d(2020, 1, 1), d(2022, 1, 1)),
            _v("A", d(2021, 1, 1), None),  # overlap
            _v("B", d(2020, 1, 1), d(2021, 1, 1)),
            _v("B", d(2022, 1, 1), None),  # gap
            _v("C", d(2022, 1, 1), d(2022, 1, 1)),  # empty
            _v("D", d(2020, 1, 1), d(2022, 1, 1)),
            _v("D", d(2022, 1, 1), None),  # fine
        ],
        [],
    )
    found = temporal_problems(cons)
    assert [p.split(":")[0] for p in found] == ["A", "B", "C"]


def test_reference_cycles() -> None:
    refs = [
        Reference("a", "b", True, ""),
        Reference("b", "c", True, ""),
        Reference("c", "a", True, ""),
        Reference("c", "d", True, ""),
        Reference("d", "x", False, ""),  # unresolved edges are ignored
    ]
    assert reference_cycles(refs) == [["a", "b", "c", "a"]]
    assert reference_cycles(refs[:2]) == []


def test_doc_slug_is_ascii_like_the_manifest() -> None:
    assert (
        doc_slug(D100) == "100-2019-ND-CP"
        and doc_slug("36/2024/QH15") == "36-2024-QH15"
    )


def _effective(n: int, year: int) -> Article:
    text = f"Nghị định này có hiệu lực thi hành từ ngày 01 tháng 01 năm {year}."
    return Article(n, "Hiệu lực thi hành", None, None, text)


def test_validate_report_and_review_on_fixtures() -> None:
    parsed = {
        D100: parse([_lines("100-2019-ND-CP/article6.txt")]) + [_effective(84, 2020)],
        D123: parse([_lines("123-2021-ND-CP/article2.txt")]) + [_effective(4, 2022)],
    }
    report, review = validate(parsed, {}, {D100: date(2026, 5, 15)})
    e = report["documents"][D100]
    assert e["amendment_commands"] == 132  # 106 parsed + 26 phrase-level
    assert e["versions_from_amendments"] > 0 and e["temporal_problems"] == 0
    # commands aimed at Articles missing from the fixture are reported, not dropped
    checks = {i["check"] for i in review[D100]}
    assert {"consolidation", "structure"} <= checks
    reasons = [i["reason"] for i in review[D100] if i["check"] == "consolidation"]
    assert sum(r.startswith("phrase-level") for r in reasons) == 26
    assert any(r.startswith("target not in force") for r in reasons)
    sample = report["spot_check"]["records"]
    assert sample and all(r["ok"] is None for r in sample)
    assert report["spot_check"]["precision"] is None
