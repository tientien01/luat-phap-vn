"""One command that amends some units and adds others ("Sửa đổi, bổ sung các
khoản 8, 9, 10 và bổ sung khoản 11 vào sau khoản 10 như sau:"): consolidation
used to read the added units as amended ones and drop the whole command.

Fixtures are verbatim excerpts of the files in data/raw/: Law 15/2012 Arts. 125,
126, 141; Law 67/2020 Art. 1 cls. 64, 65 and Art. 3; Law 88/2025 Art. 1 cl. 25
and Art. 2; Law 36/2024 Art. 9 cls. 17-19 and Art. 88; Law 118/2025 Art. 7
cl. 2 and Art. 11.
"""

from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import (
    Consolidation,
    Unparsed,
    amendment_commands,
    as_of,
    block_units,
    run,
)
from luatgt.ingest.parse import Article, Clause, parse

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "compound"
L15, L67, L88 = "15/2012/QH13", "67/2020/QH14", "88/2025/QH15"
L36, L118 = "36/2024/QH15", "118/2025/QH15"
BEFORE, EFFECTIVE = date(2021, 12, 31), date(2022, 1, 1)


def _articles(file: str) -> list[Article]:
    return parse([(FIXTURES / file).read_text(encoding="utf-8").splitlines()])


@pytest.fixture(scope="module")
def law_15() -> Consolidation:
    parsed = {
        L15: _articles("15-2012-QH13.txt"),
        L67: _articles("67-2020-QH14.txt"),
        L88: _articles("88-2025-QH15.txt"),
    }
    results, _ = run(parsed, {})
    return results[L15]


def _text(cons: Consolidation, pid: str, when: date) -> str | None:
    v = as_of(cons, pid, when)
    return None if v is None else v.content


def _one_command(head: str, block: str) -> tuple[list[object], list[Unparsed]]:
    article = Article(1, "Sửa đổi, bổ sung một số điều của Luật Đường bộ", "", [])
    article.clauses.append(Clause(1, f"{head} “{block}”."))
    cmds, bad = amendment_commands(L118, article)
    found: list[object] = [
        (c.op, c.targets, [u.id for u in block_units("X", c.block, "5")]) for c in cmds
    ]
    return found, bad


def test_holding_period_changes_on_the_effective_date(law_15: Consolidation) -> None:
    versions = [v for v in law_15.versions if v.provision_id == f"{L15}#D125.K8"]
    assert [(v.valid_from, v.valid_to, v.amended_by) for v in versions] == [
        (date(2013, 7, 1), EFFECTIVE, None),
        (EFFECTIVE, None, f"{L67}#D1.K64.b"),
    ]
    assert "là 07 ngày, kể từ ngày tạm giữ" in versions[0].content
    assert "không quá 07 ngày làm việc" in versions[1].content
    assert "không quá 10 ngày làm việc" in versions[1].content


def test_confiscation_notice_changes_on_the_effective_date(
    law_15: Consolidation,
) -> None:
    k4 = f"{L15}#D126.K4"
    versions = [v for v in law_15.versions if v.provision_id == k4]
    assert [(v.valid_from, v.valid_to, v.amended_by) for v in versions] == [
        (date(2013, 7, 1), EFFECTIVE, None),
        (EFFECTIVE, None, f"{L67}#D1.K65.b"),
    ]
    assert "trong thời hạn 30 ngày" in versions[0].content
    assert _text(law_15, f"{k4}.a", BEFORE) is None
    point_a = _text(law_15, f"{k4}.a", EFFECTIVE)
    assert point_a is not None
    assert "thông báo cho họ 02 lần" in point_a
    assert "Hết thời hạn 01 tháng, kể từ ngày thông báo lần thứ hai" in point_a


def test_added_units_start_with_the_amendment(law_15: Consolidation) -> None:
    added = ["D125.K5a", "D125.K5a.a", "D125.K5b", "D125.K5c", "D125.K11"]
    added += ["D126.K4a", "D126.K4b"]
    for unit in added:
        assert _text(law_15, f"{L15}#{unit}", BEFORE) is None, unit
        assert _text(law_15, f"{L15}#{unit}", EFFECTIVE), unit


def test_a_later_law_can_add_points_to_an_added_clause(law_15: Consolidation) -> None:
    # 88/2025 Art. 1 cl. 25(đ) adds points c, d to cl. 5a, which 67/2020 added
    point = f"{L15}#D125.K5a.c"
    assert _text(law_15, point, date(2025, 6, 30)) is None
    text = _text(law_15, point, date(2025, 7, 1))
    assert text is not None and text.startswith("Hàng siêu trường, siêu trọng")
    assert law_15.problems == []


def test_article_named_after_the_added_units() -> None:
    # 118/2025 Art. 7 cl. 2: only the last unit names its Article ("... Điều 9")
    parsed = {L36: _articles("36-2024-QH15.txt"), L118: _articles("118-2025-QH15.txt")}
    results, _ = run(parsed, {})
    law = results[L36]
    [start] = {v.valid_from for v in law.versions if v.amended_by}
    [old, new] = [v for v in law.versions if v.provision_id == f"{L36}#D9.K18"]
    assert (old.valid_to, new.valid_from) == (start, start)
    assert _text(law, f"{L36}#D9.K18a", start)
    assert law.problems == []


def test_points_take_the_clause_named_after_the_added_ones() -> None:
    found, bad = _one_command(
        "Sửa đổi, bổ sung điểm a và bổ sung điểm c vào sau điểm b khoản 2 Điều 5"
        " như sau:",
        "a) Một;\nc) Ba;",
    )
    assert bad == []
    assert [(op, targets) for op, targets, _ in found] == [  # type: ignore[misc]
        ("amend", (("5", "2", "a"),)),
        ("insert", (("5", "2", "b"),)),
    ]


@pytest.mark.parametrize(
    "block",
    [
        pytest.param("3. Ba.", id="added-clause-missing"),
        pytest.param("3. Ba.\n4. Bốn.\n5. Năm.", id="unnamed-clause"),
    ],
)
def test_quote_that_does_not_match_the_command_is_reported(block: str) -> None:
    # the quote must restate exactly the units the command names, or a person
    # decides: nothing is applied by halves
    found, bad = _one_command(
        "Sửa đổi, bổ sung khoản 3 và bổ sung khoản 4 vào sau khoản 3 Điều 5 như sau:",
        block,
    )
    assert found == []
    assert len(bad) == 1
