"""Acceptance tests for M4 step 3."""

import json
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

import pytest

from luatgt.ingest.consolidate import Provision, Version

DECREE = "168/2024/NĐ-CP"
LAW = "36/2024/QH15"
START = date(2025, 1, 1)
AMENDMENT = date(2026, 7, 1)
HEADING = "Xử phạt người điều khiển xe mô tô, xe gắn máy"
FINE = (
    "Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe "
    "thực hiện một trong các hành vi vi phạm sau đây:"
)
VIOLATION = "Không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường;"


@pytest.fixture
def decree() -> list[Provision]:
    article = f"{DECREE}#D6"
    clause = f"{article}.K1"
    return [
        Provision(article, DECREE, "6", None, None, None, HEADING, ""),
        Provision(clause, DECREE, "6", "1", None, article, "", FINE),
        Provision(f"{clause}.a", DECREE, "6", "1", "a", clause, "", VIOLATION),
    ]


@pytest.fixture
def law() -> list[Provision]:
    article = f"{LAW}#D10"
    clause = f"{article}.K1a"
    return [
        Provision(
            article, LAW, "10", None, None, None, "Quy tắc chung", "Văn bản này."
        ),
        Provision(clause, LAW, "10", "1a", None, article, "", "Đi bên phải."),
        Provision(
            f"{clause}.a", LAW, "10", "1a", "a", clause, "", "Đi đúng làn đường."
        ),
        Provision(f"{article}.K1", LAW, "10", "1", None, article, "", "Thắt dây đai."),
    ]


def _versions(provisions: list[Provision]) -> list[Version]:
    return [Version(p.id, p.heading, p.text, START, None, None) for p in provisions]


def test_doc_label() -> None:
    # M4 acceptance criterion 1; Interfaces (steps 3–7), doc_label.
    from luatgt.ingest.index import doc_label

    assert doc_label(LAW) == "Luật 36/2024/QH15"
    assert doc_label(DECREE) == "Nghị định 168/2024/NĐ-CP"


def test_decree_point_unit_text_and_identity(decree: list[Provision]) -> None:
    # M4 acceptance criterion 2; SPEC §5.2 and Interfaces (steps 3–7), Chunk.text.
    from luatgt.ingest.index import chunk_document

    (chunk,) = chunk_document(
        DECREE, decree, _versions(decree), count_tokens=lambda s: len(s.split())
    )
    point_id = f"{DECREE}#D6.K1.a"
    assert chunk.id == f"{point_id}@2025-01-01"
    assert chunk.document_id == DECREE
    assert chunk.provision_ids == (point_id,)
    assert chunk.text == (
        f"[Nghị định {DECREE} > Điều 6. {HEADING} > Khoản 1 > Điểm a]\n"
        f"{FINE}\n{VIOLATION}\nHiệu lực: từ 01/01/2025 đến nay"
    )


def test_decree_clause_unit_requires_no_points(decree: list[Provision]) -> None:
    # M4 acceptance criterion 3; Interfaces (steps 3–7), decree units.
    from luatgt.ingest.index import chunk_document

    leaf = replace(decree[1], id=f"{DECREE}#D6.K2", clause="2", text="Phạt cảnh cáo.")
    provisions = [*decree, leaf]
    chunks = chunk_document(
        DECREE, provisions, _versions(provisions), count_tokens=lambda s: len(s.split())
    )
    assert sorted(chunk.provision_ids for chunk in chunks) == [
        (decree[2].id,),
        (leaf.id,),
    ]
    leaf_chunk = next(chunk for chunk in chunks if chunk.provision_ids == (leaf.id,))
    assert leaf_chunk.text.splitlines()[0] == (
        f"[Nghị định {DECREE} > Điều 6. {HEADING} > Khoản 2]"
    )


def test_clause_amendment_splits_unchanged_point(decree: list[Provision]) -> None:
    # M4 acceptance criterion 4; Interfaces (steps 3–7), interval splits and validity line.
    from luatgt.ingest.index import chunk_document

    article, clause, point = _versions(decree)
    new_fine = FINE.replace("400.000", "500.000")
    versions = [
        article,
        replace(clause, valid_to=AMENDMENT),
        replace(clause, valid_from=AMENDMENT, content=new_fine),
        point,
    ]
    pieces = chunk_document(
        DECREE, decree, versions, count_tokens=lambda s: len(s.split())
    )
    old, new = sorted(pieces, key=lambda chunk: chunk.valid_from)
    assert (old.valid_from, old.valid_to) == (START, AMENDMENT)
    assert (new.valid_from, new.valid_to) == (AMENDMENT, None)
    assert old.text.splitlines()[1:] == [
        FINE,
        VIOLATION,
        "Hiệu lực: từ 01/01/2025 đến hết 30/06/2026",
    ]
    assert new.text.splitlines()[1:] == [
        new_fine,
        VIOLATION,
        "Hiệu lực: từ 01/07/2026 đến nay",
    ]


def test_adjacent_pieces_with_identical_text_merge(decree: list[Provision]) -> None:
    # M4 acceptance criterion 5; Interfaces (steps 3–7), adjacent intervals.
    from luatgt.ingest.index import chunk_document

    article, clause, point = _versions(decree)
    versions = [
        replace(article, valid_to=AMENDMENT),
        replace(article, valid_from=AMENDMENT),
        clause,
        point,
    ]
    (chunk,) = chunk_document(
        DECREE, decree, versions, count_tokens=lambda s: len(s.split())
    )
    assert (chunk.valid_from, chunk.valid_to) == (START, None)
    assert chunk.text.splitlines()[-1] == "Hiệu lực: từ 01/01/2025 đến nay"


def test_repealed_point_has_no_chunk_after_end(decree: list[Provision]) -> None:
    # M4 acceptance criterion 6; Interfaces (steps 3–7), unit must have a version.
    from luatgt.ingest.index import chunk_document

    article, clause, point = _versions(decree)
    versions = [article, clause, replace(point, valid_to=AMENDMENT)]
    (chunk,) = chunk_document(
        DECREE, decree, versions, count_tokens=lambda s: len(s.split())
    )
    assert chunk.provision_ids == (point.provision_id,)
    assert (chunk.valid_from, chunk.valid_to) == (START, AMENDMENT)


def test_law_article_within_limit_keeps_ordered_body(law: list[Provision]) -> None:
    # M4 acceptance criterion 7; SPEC §5.2 and Interfaces (steps 3–7), law Article units.
    from luatgt.ingest.index import chunk_document

    (chunk,) = chunk_document(
        LAW, law, _versions(law), count_tokens=lambda s: len(s.split()), limit=800
    )
    assert chunk.provision_ids == tuple(p.id for p in law)
    assert chunk.text.splitlines()[1:-1] == [
        "Văn bản này.",
        "1a. Đi bên phải.",
        "a) Đi đúng làn đường.",
        "1. Thắt dây đai.",
    ]


@pytest.mark.parametrize("article_content", ["Văn bản này.", ""])
def test_law_article_over_limit_splits_by_clause(
    law: list[Provision], article_content: str
) -> None:
    # M4 acceptance criterion 8; SPEC §5.2 and Interfaces (steps 3–7), oversize law Articles.
    from luatgt.ingest.index import chunk_document

    article, clause, point, last = law
    provisions = [replace(article, text=article_content), clause, point, last]
    chunks = chunk_document(
        LAW,
        provisions,
        _versions(provisions),
        count_tokens=lambda s: len(s.split()),
        limit=25,
    )
    by_unit = {chunk.provision_ids[0]: chunk for chunk in chunks}
    expected_units = {clause.id, last.id}
    if article_content:
        expected_units.add(article.id)
        assert by_unit[article.id].provision_ids == (article.id,)
        assert by_unit[article.id].text.splitlines()[1:-1] == [article_content]
    assert len(chunks) == len(expected_units)
    assert set(by_unit) == expected_units
    assert by_unit[last.id].provision_ids == (last.id,)
    first = by_unit[clause.id]
    assert first.provision_ids == (clause.id, point.id)
    assert (
        first.text.splitlines()[0]
        == f"[Luật {LAW} > Điều 10. Quy tắc chung > Khoản 1a]"
    )
    assert f"a) {point.text}" in first.text.splitlines()


def test_law_clause_version_splits_article_interval(law: list[Provision]) -> None:
    # M4 acceptance criterion 9; Interfaces (steps 3–7), law descendant boundaries.
    from luatgt.ingest.index import chunk_document

    article, clause, point, last = _versions(law)
    versions = [
        article,
        replace(clause, valid_to=AMENDMENT),
        replace(clause, valid_from=AMENDMENT, content="Đi về bên phải theo chiều đi."),
        point,
        last,
    ]
    chunks = chunk_document(LAW, law, versions, count_tokens=lambda s: len(s.split()))
    old, new = sorted(chunks, key=lambda chunk: chunk.valid_from)
    assert old.provision_ids == new.provision_ids == tuple(p.id for p in law)
    assert (old.valid_from, old.valid_to) == (START, AMENDMENT)
    assert (new.valid_from, new.valid_to) == (AMENDMENT, None)
    assert "1a. Đi bên phải." in old.text.splitlines()
    assert "1a. Đi về bên phải theo chiều đi." in new.text.splitlines()


def test_load_chunks_reads_json_in_filename_order(tmp_path: Path) -> None:
    # M4 acceptance criterion 10; Interfaces (steps 3–7), load_chunks.
    from luatgt.ingest.index import load_chunks

    for filename, doc_id in [
        ("z-first-written.json", DECREE),
        ("a-last-written.json", LAW),
    ]:
        provision = Provision(
            f"{doc_id}#D1", doc_id, "1", None, None, None, "Phạm vi", "Quy định."
        )
        payload = {
            "document_id": doc_id,
            "provisions": [asdict(provision)],
            "versions": [asdict(_versions([provision])[0])],
        }
        (tmp_path / filename).write_text(
            json.dumps(payload, default=date.isoformat), encoding="utf-8"
        )
    (tmp_path / "ignore.txt").write_text(
        "not a consolidated document", encoding="utf-8"
    )

    chunks = load_chunks(count_tokens=lambda s: len(s.split()), folder=tmp_path)
    assert [chunk.document_id for chunk in chunks] == [LAW, DECREE]


def test_load_chunks_skips_articles_whose_commands_were_consolidated(
    tmp_path: Path,
) -> None:
    # Codex branch review P1: an amending Article's text lives on in the
    # amended document with its own dates, so indexing the command too lets a
    # staged rule bypass the period filter.
    from luatgt.ingest.index import load_chunks

    amending = "238/2026/NĐ-CP"
    target = Provision(f"{DECREE}#D20", DECREE, "20", None, None, None, "Xe", "")
    command = Provision(
        f"{amending}#D7", amending, "7", None, None, None, "Sửa đổi Điều 20", ""
    )
    point = Provision(
        f"{amending}#D7.K1", amending, "7", "1", None, command.id, "", "Bổ sung."
    )
    in_force = Provision(
        f"{amending}#D20", amending, "20", None, None, None, "Hiệu lực", "Từ nay."
    )
    staged = date(2029, 1, 1)
    docs = {
        DECREE: (
            [target],
            [Version(target.id, "Xe", "Phạt camera.", staged, None, point.id)],
        ),
        amending: ([command, point, in_force], _versions([command, point, in_force])),
    }
    for i, (doc_id, (provisions, versions)) in enumerate(docs.items()):
        payload = {
            "document_id": doc_id,
            "provisions": [asdict(p) for p in provisions],
            "versions": [asdict(v) for v in versions],
        }
        (tmp_path / f"{i}.json").write_text(
            json.dumps(payload, default=date.isoformat), encoding="utf-8"
        )

    chunks = load_chunks(count_tokens=lambda s: len(s.split()), folder=tmp_path)
    assert {(c.document_id, c.provision_ids[0], c.valid_from) for c in chunks} == {
        (DECREE, target.id, staged),
        (amending, in_force.id, START),
    }


def test_law_chunks_keep_reading_order_and_require_active_article_intro(
    law: list[Provision],
) -> None:
    # M4 round 2, accepted review finding 4: reading order and per-interval intros.
    from luatgt.ingest.index import chunk_document

    article, inserted, _, numbered = law
    provisions = [article, inserted, numbered]
    article_version, inserted_version, numbered_version = _versions(provisions)
    (whole,) = chunk_document(
        LAW,
        provisions,
        [article_version, numbered_version, inserted_version],
        count_tokens=len,
    )

    first_start = date(2020, 1, 1)
    intro_start = date(2022, 1, 1)
    split = chunk_document(
        LAW,
        provisions,
        [
            replace(
                article_version,
                valid_from=first_start,
                valid_to=intro_start,
                content="",
            ),
            replace(article_version, valid_from=intro_start),
            replace(inserted_version, valid_from=first_start),
            replace(numbered_version, valid_from=first_start),
        ],
        count_tokens=len,
        limit=1,
    )
    intros = [
        (chunk.valid_from, chunk.valid_to, chunk.text.splitlines()[1:-1])
        for chunk in split
        if chunk.provision_ids == (article.id,)
    ]

    assert {
        "members": whole.provision_ids,
        "body": whole.text.splitlines()[1:-1],
        "article_intros": intros,
    } == {
        "members": (article.id, inserted.id, numbered.id),
        "body": [article.text, f"1a. {inserted.text}", f"1. {numbered.text}"],
        "article_intros": [(intro_start, None, [article.text])],
    }
