"""§5.4 checks, manual review items and the coverage report, on fixtures."""

from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import Consolidation, Version, doc_slug
from luatgt.ingest.parse import Article, parse
from luatgt.ingest.references import Reference
from luatgt.ingest.validate import (
    carry_grades,
    cross_check,
    reference_cycles,
    spot_check_summary,
    temporal_problems,
    validate,
    vbhn_units,
    wilson,
)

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
    report, review = validate(parsed, {D100: 86}, {D100: date(2026, 5, 15)})
    e = report["documents"][D100]
    # 2 of 86 Articles parsed: coverage says so; each parsed Article is sound
    assert e["article_coverage_pct"] == 2.3
    assert 0 <= e["structure_ok_pct"] <= 100
    assert e["amendment_commands"] == 132  # 106 unit commands + 26 phrase sentences
    assert e["versions_from_amendments"] > 0 and e["temporal_problems"] == 0
    # commands aimed at Articles missing from the fixture are reported, not dropped
    checks = {i["check"] for i in review[D100]}
    assert {"consolidation", "structure"} <= checks
    reasons = [i["reason"] for i in review[D100] if i["check"] == "consolidation"]
    # most targets are Articles missing from the fixture: reported, not dropped
    assert (
        sum(r.startswith(("phrase not found", "target not in force")) for r in reasons)
        > 20
    )
    assert any(r.startswith("target not in force") for r in reasons)
    sample = report["spot_check"]["records"]
    assert sample and all(r["ok"] is None for r in sample)
    assert report["spot_check"]["precision"] is None


def test_vbhn_units_drop_headings_footnotes_and_repealed() -> None:
    lines = [
        "Điều 1. Phạm vi điều chỉnh",
        "1. Nghị định này quy định[1] về xử phạt.",
        "Mục 2. VI PHẠM QUY ĐỊNH VỀ KẾT CẤU HẠ TẦNG",
        "Điều 4a. Hành vi đã kết thúc",
        "5.[19] Phạt tiền từ 1.000.000 đồng:",
        "a) Đi ngược chiều;",
        "b)[20] (được bãi bỏ)",
        "Điều 83. Bãi bỏ[44] (được bãi bỏ)",
        "[1] Footnote text that must not leak into Article 83.",
    ]
    units = vbhn_units(lines)
    assert units["D1.K1"] == "Nghị định này quy định về xử phạt"
    assert units["D4a.K5"] == "Phạt tiền từ 1.000.000 đồng"
    assert "D4a.K5.b" not in units and "D83" not in units
    assert all("VI PHẠM" not in t and "Footnote" not in t for t in units.values())


def test_cross_check_statuses() -> None:
    from luatgt.ingest.consolidate import Provision

    p = Provision(f"{D100}#D1.K1", D100, "1", "1", None, f"{D100}#D1", "", "")
    q = Provision(f"{D100}#D1.K2", D100, "1", "2", None, f"{D100}#D1", "", "")
    cons = Consolidation(
        {p.id: p, q.id: q},
        [
            Version(
                p.id, "", "Phạt tiền từ 300.000 đồng;", date(2020, 1, 1), None, None
            ),
            Version(q.id, "", "Văn bản khác hẳn", date(2020, 1, 1), None, None),
        ],
        [],
    )
    vbhn = {"D1.K1": "Phạt tiền từ 300.000 đồng", "D1.K2": "Một nội dung", "D1.K3": "x"}
    got = cross_check(cons, vbhn, date(2023, 6, 1))
    assert {k: v["status"] for k, v in got["items"].items()} == {
        "D1.K1": "match",
        "D1.K2": "differs",
        "D1.K3": "only_vbhn",
    }


def test_wilson_interval_and_spot_check_summary() -> None:
    assert wilson(49, 50) == (0.895, 0.996)
    records = [
        {
            "kind": "version",
            "provision_id": "a",
            "amended_by": "x",
            "review": True,
            "ok": True,
        },
        {
            "kind": "reference",
            "from": "b",
            "review": True,
            "ok": False,
            "note": "wrong target",
        },
        {
            "kind": "version",
            "provision_id": "c",
            "review": False,
            "precheck": "match",
            "ok": None,
        },
    ]
    # a VBHN match is only a hint: it checks no validity dates, so a person
    # still grades the record
    with pytest.raises(ValueError, match="1 records still need"):
        spot_check_summary(records)
    records[2]["ok"] = True
    s = spot_check_summary(records)
    assert (s["correct"], s["checked"], s["vbhn_precheck_match"]) == (2, 3, 1)
    assert s["wrong"] == [{"id": "b", "note": "wrong target"}]
    assert s["by_kind"] == {
        "amended version": {"ok": 1, "wrong": 0},
        "reference": {"ok": 0, "wrong": 1},
        "original version": {"ok": 1, "wrong": 0},
    }


def test_fresh_sheet_without_precheck_needs_every_grade() -> None:
    fresh = [{"kind": "version", "provision_id": p, "ok": True} for p in "ab"]
    assert spot_check_summary(fresh)["checked"] == 2
    fresh[1]["ok"] = None
    with pytest.raises(ValueError, match="still need"):
        spot_check_summary(fresh)


def test_grades_carry_over_only_to_identical_records() -> None:
    old = [
        {"kind": "version", "provision_id": "a", "content": "x", "ok": True},
        {"kind": "version", "provision_id": "b", "content": "y", "ok": False},
    ]
    new = [
        {"kind": "version", "provision_id": "a", "content": "x", "ok": None},
        {"kind": "version", "provision_id": "b", "content": "changed", "ok": None},
    ]
    assert [r["ok"] for r in carry_grades(new, old)] == [True, None]
