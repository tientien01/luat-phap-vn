"""Acceptance tests for the deferred M4 amendment chains."""

from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import (
    amended_document,
    amendment_commands,
    article_text,
    as_of,
    block_units,
    run,
)
from luatgt.ingest.fetch import ManifestError, load_manifest
from luatgt.ingest.parse import Article, parse

FIXTURES = Path(__file__).resolve().parent / "fixtures"
D168 = "168/2024/NĐ-CP"
D238 = "238/2026/NĐ-CP"
L118 = "118/2025/QH15"


def _excerpt(file: str, *numbers: int) -> list[Article]:
    lines = (FIXTURES / file).read_text(encoding="utf-8").splitlines()
    articles = {article.number: article for article in parse([lines])}
    return [articles[number] for number in numbers]


@pytest.mark.parametrize(
    ("file", "number", "default", "expected"),
    [
        pytest.param("m4/238-2026-ND-CP.txt", 2, D168, D168, id="decree-default"),
        pytest.param(
            "m4/238-2026-ND-CP.txt", 2, None, None, id="decree-without-default"
        ),
        pytest.param("m4/238-2026-ND-CP.txt", 18, D168, D168, id="bo-sung-default"),
        pytest.param("m4/238-2026-ND-CP.txt", 20, D168, None, id="effective-date"),
        pytest.param("m4/67-2020-QH14.txt", 1, None, "15/2012/QH13", id="law-67"),
        pytest.param("m4/88-2025-QH15.txt", 1, None, "15/2012/QH13", id="law-88"),
        pytest.param("m4/118-2025-QH15.txt", 7, None, "36/2024/QH15", id="traffic-law"),
        pytest.param("m4/118-2025-QH15.txt", 8, None, "35/2024/QH15", id="road-law"),
        pytest.param(
            "m4/118-2025-QH15.txt", 1, None, "Luật Cảnh vệ", id="outside-corpus"
        ),
        pytest.param(
            "123-2021-ND-CP/article2.txt", 2, None, "100/2019/NĐ-CP", id="explicit-id"
        ),
    ],
)
def test_amended_document_on_real_titles(
    file: str, number: int, default: str | None, expected: str | None
) -> None:
    # Source: M4 step 1 interface and corpus §3.1 relations.
    [article] = _excerpt(file, number)
    result = (
        amended_document(article)
        if default is None
        else amended_document(article, default=default)
    )
    assert result == expected


def test_article_context_from_decree_title_and_straight_quotes() -> None:
    # Source: M4 step 1 Article context and 238/2026 Art. 2 cls. 1–2.
    [article] = _excerpt("m4/238-2026-ND-CP.txt", 2)
    commands, unparsed = amendment_commands(D238, article)

    assert unparsed == []
    insertion, replacement = commands
    assert (insertion.op, insertion.targets) == ("insert", (("6", "1", None),))
    assert [unit.id for unit in block_units(D168, insertion.block, "6", None)] == [
        f"{D168}#D6.K1a"
    ]
    assert (replacement.op, replacement.targets) == ("amend", (("6", "3", "m"),))
    assert replacement.block.startswith("m) Chở trẻ em dưới 10 tuổi")


def test_article_context_from_parent_clause_heading() -> None:
    # Source: M4 step 1 Article context and 67/2020 Art. 1 cl. 4 points a–c.
    [article] = _excerpt("m4/67-2020-QH14.txt", 1)
    commands, unparsed = amendment_commands("67/2020/QH14", article)

    assert unparsed == []
    assert Counter(
        target
        for command in commands
        if command.op == "amend"
        for target in command.targets
    ) == Counter([("6", "1", "a"), ("6", "2", "a"), ("6", "2", "b")])
    [insertion] = [command for command in commands if command.op == "insert"]
    assert insertion.targets == (("6", "2", "d"),)
    assert [
        unit.id for unit in block_units("15/2012/QH13", insertion.block, "6", "2")
    ] == ["15/2012/QH13#D6.K2.đ"]


def test_phrase_replace_yields_one_edit_per_listed_target() -> None:
    # Source: M4 step 1 phrase replacement, chunking §5.4 and 238/2026 Art. 19 cl. 11.
    # Command shape follows tests/test_consolidate.py::test_parse_phrases (M2).
    [article] = _excerpt("m4/238-2026-ND-CP.txt", 19)
    commands, unparsed = amendment_commands(D238, article)

    assert unparsed == []
    targets = (
        ("3", "3", "q"),
        ("3", "3", "r"),
        ("13", "3", "d"),
        ("13", "4", "b"),
        ("18", "3", "c"),
        ("21", "2", "a"),
        ("21", "2", "d"),
        ("21", "5", "a"),
        ("21", "5", "d"),
        ("21", "6", "a"),
        ("21", "6", "b"),
        ("21", "7", "a"),
        ("21", "7", "b"),
        ("21", "8", "a"),
        ("21", "8", "b"),
        ("26", "1", "a"),
        ("26", "3", None),
        ("26", "5", None),
        ("32", "1", "b"),
        ("32", "11", "d"),
        ("32", "14", "h"),
        ("32", "18", "c"),
        ("32", "18", "d"),
        ("32", "19", "đ"),
        ("32", "19", "g"),
        ("32", "20", None),
        ("40", "4", "a"),
        ("48", "3", None),
    )
    assert [(cmd.op, cmd.targets, cmd.part, cmd.block) for cmd in commands] == [
        ("phrase", targets, "giấy chứng nhận kiểm định", "chứng nhận kiểm định")
    ]


def test_run_applies_decree_238_from_its_effective_date() -> None:
    # Source: M4 step 1 run interface, corpus §3.1 and 238/2026 Arts. 2 and 20.
    # The old Art. 6 is a minimal reconstruction for the temporal test.
    old_text = "Không sử dụng thiết bị an toàn phù hợp khi chở trẻ em dưới 10 tuổi;"
    base = parse(
        [
            [
                "Điều 6. Xử phạt người điều khiển xe ô tô",
                "1. Phạt tiền đối với hành vi vi phạm quy tắc giao thông.",
                "3. Phạt tiền đối với một trong các hành vi vi phạm sau đây:",
                f"m) {old_text}",
            ]
        ]
    )
    base += _excerpt("168-2024-ND-CP/articles52-55.txt", 53)
    parsed = {D168: base, D238: _excerpt("m4/238-2026-ND-CP.txt", 2, 20)}
    results, _ = run(parsed, {}, amends={D238: D168})
    consolidation = results[D168]

    before = date(2026, 8, 14)
    effective = date(2026, 8, 15)
    point_id = f"{D168}#D6.K3.m"
    inserted_id = f"{D168}#D6.K1a"
    old = as_of(consolidation, point_id, before)
    new = as_of(consolidation, point_id, effective)
    assert old is not None and old.content == old_text
    assert new is not None and new.content.startswith("Chở trẻ em dưới 10 tuổi")
    assert as_of(consolidation, inserted_id, before) is None
    inserted = as_of(consolidation, inserted_id, effective)
    assert inserted is not None and inserted.content.startswith("Phạt cảnh cáo")
    rendered = article_text(consolidation, f"{D168}#D6", effective)
    assert rendered is not None
    assert rendered.index("Phạt cảnh cáo") < rendered.index("Phạt tiền đối với hành vi")


def test_amend_heading_with_unquoted_point_is_one_command() -> None:
    # Source: 238/2026 Art. 8 cls. 3–4 (data/raw/238-2026-ND-CP.docx). The
    # official cl. 3 quotes its new point c with no opening quote mark; cl. 4
    # is a heading whose points are commands of their own.
    [article] = _excerpt("m4/238-2026-ND-CP.txt", 8)
    commands, unparsed = amendment_commands(D238, article)

    assert unparsed == []
    assert [(cmd.op, cmd.targets, cmd.source) for cmd in commands] == [
        ("amend", (("21", "5", "c"),), f"{D238}#D8.K3"),
        ("amend", (("21", "8", "d"), ("21", "8", "đ")), f"{D238}#D8.K4.a"),
        ("insert", (("21", "8", "đ"),), f"{D238}#D8.K4.b"),
    ]
    [unit] = block_units(D168, commands[0].block, "21", "5")
    assert unit.id == f"{D168}#D21.K5.c"
    assert unit.text.startswith("Điều khiển xe ô tô kinh doanh vận tải, xe ô tô đầu")
    assert unit.text.endswith("thiết bị giám sát hành trình lắp trên xe ô tô;")


def test_run_applies_point_quoted_without_opening_mark() -> None:
    # Source: 238/2026 Arts. 8 cl. 3 and 20; old text from 168/2024 Art. 21
    # cl. 5(c), minimal reconstruction of the clause for the temporal test.
    old_text = (
        "Điều khiển xe ô tô tham gia kinh doanh vận tải hàng hóa không lắp thiết bị"
        " giám sát hành trình;"
    )
    clause = (
        "5. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các"
        " hành vi vi phạm sau đây:"
    )
    base = parse(
        [
            [
                "Điều 21. Xử phạt các hành vi vi phạm quy định về vận tải đường bộ",
                clause,
                f"c) {old_text}",
            ]
        ]
    )
    base += _excerpt("168-2024-ND-CP/articles52-55.txt", 53)
    parsed = {D168: base, D238: _excerpt("m4/238-2026-ND-CP.txt", 8, 20)}
    results, _ = run(parsed, {}, amends={D238: D168})
    consolidation = results[D168]

    point_id = f"{D168}#D21.K5.c"
    old = as_of(consolidation, point_id, date(2026, 8, 14))
    new = as_of(consolidation, point_id, date(2026, 8, 15))
    assert old is not None and old.content == old_text
    assert new is not None and new.amended_by == f"{D238}#D8.K3"
    assert new.content.startswith("Điều khiển xe ô tô kinh doanh vận tải, xe ô tô")
    # cl. 4 targets clause 8, absent from this reconstruction: only cl. 3 counts
    assert not any(p.source.startswith(f"{D238}#D8.K3") for p in consolidation.problems)


def test_run_excludes_articles_amending_laws_outside_the_corpus() -> None:
    # Source: M4 step 1 export rule and corpus §3.1 scope for 118/2025.
    parsed = {L118: _excerpt("m4/118-2025-QH15.txt", 1, 7, 11)}
    results, _ = run(parsed, {})

    provisions = results[L118].provisions
    assert f"{L118}#D11" in provisions
    article_one = [item.id for item in provisions.values() if item.article == "1"]
    assert article_one == []


def _manifest(tmp_path: Path, amends: str) -> Path:
    path = tmp_path / "sources.yaml"
    path.write_text(
        f"""\
- id: "{D238}"
  amends: "{amends}"
  source_url: "https://example.invalid/decree-238"
  files:
    - path: "raw/238.docx"
      sha256: "{"a" * 64}"
  downloaded_at: 2026-12-03
  verified_validity_from: 2026-08-15
- id: "{D168}"
  source_url: "https://example.invalid/decree-168"
  files:
    - path: "raw/168.docx"
      sha256: "{"b" * 64}"
  downloaded_at: 2026-12-03
  verified_validity_from: 2025-01-01
""",
        encoding="utf-8",
    )
    return path


def test_manifest_rejects_amends_id_absent_from_manifest(tmp_path: Path) -> None:
    # Source: M4 step 1 Document.amends manifest contract.
    path = _manifest(tmp_path, "100/2019/NĐ-CP")
    with pytest.raises(ManifestError):
        load_manifest(path)


def test_manifest_loads_document_amends(tmp_path: Path) -> None:
    # Source: M4 step 1 Document.amends manifest contract.
    path = _manifest(tmp_path, D168)
    documents = {document.id: document for document in load_manifest(path)}
    assert documents[D238].amends == D168
