"""Consolidation tests on real Decree 100/2019, 123/2021, 168/2024 excerpts."""

from pathlib import Path

from luatgt.ingest.consolidate import flatten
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
