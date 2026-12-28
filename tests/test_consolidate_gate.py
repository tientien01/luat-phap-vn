"""Ingest stops on an amendment it could not apply (SPEC §5.4: nothing is
silently dropped), unless a person accepted that exact failure."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from luatgt.ingest import consolidate, fetch, text
from luatgt.ingest.consolidate import (
    AcceptedError,
    Consolidation,
    Unparsed,
    load_accepted,
    unreviewed_problems,
)
from luatgt.ingest.validate import validate

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
L15, L67 = "15/2012/QH13", "67/2020/QH14"
CMD = f"{L67}#D1.K18"
CLASH = "inserted unit exists: ['15/2012/QH13#D44.K1']"


def _results(*reasons: str) -> dict[str, Consolidation]:
    return {L15: Consolidation({}, [], [Unparsed(CMD, "New text", r) for r in reasons])}


def _accepted(*reasons: str) -> dict[tuple[str, str], frozenset[str]]:
    return {(L15, CMD): frozenset(f"{r} | New text" for r in reasons)}


def test_an_unreviewed_failure_names_the_command_the_reason_and_the_text() -> None:
    [message] = unreviewed_problems(_results(CLASH), [], {})
    assert all(part in message for part in (L15, CMD, CLASH, "New text"))


def test_an_accepted_failure_passes_even_when_listed_twice() -> None:
    assert unreviewed_problems(_results(CLASH, CLASH), [], _accepted(CLASH)) == []


def test_a_new_failure_of_an_accepted_command_is_reported() -> None:
    [message] = unreviewed_problems(
        _results(CLASH, "phrase not found in X"), [], _accepted(CLASH)
    )
    assert "phrase not found in X" in message


def test_an_accepted_failure_that_is_gone_is_reported() -> None:
    # a stale entry would hide the same failure if it came back
    [message] = unreviewed_problems(_results(), [], _accepted(CLASH))
    assert CMD in message and "no longer" in message


def test_accepting_one_text_does_not_accept_another_with_the_same_reason() -> None:
    # one Law can hold several unread dates, one command several phrases
    why = "staged date not a fixed day"
    accepted = {(L15, L15): frozenset({f"{why} | Điều 1 ..."})}
    known, new = Unparsed(L15, "Điều 1\n ...", why), Unparsed(L15, "Điều 2 ...", why)
    assert unreviewed_problems({}, [known], accepted) == []
    [message] = unreviewed_problems({}, [known, new], accepted)
    assert "Điều 2 ..." in message


def test_unread_effective_dates_are_reported() -> None:
    odd = Unparsed(L67, "", "no effective date found")  # drops the whole document
    [message] = unreviewed_problems({}, [odd], {})
    assert L67 in message and "no effective date found" in message
    accepted = {(L67, L67): frozenset({"no effective date found | "})}
    assert unreviewed_problems({}, [odd], accepted) == []


@pytest.mark.parametrize(
    "entry",
    [
        pytest.param("- {document: a, command: b, failures: [r]}", id="no-why"),
        pytest.param("- {document: a, command: b, failures: [r], why: ''}", id="blank"),
        pytest.param("- {document: a, command: b, failures: [], why: w}", id="none"),
        pytest.param("- {document: a, command: b, failures: r, why: w}", id="string"),
        pytest.param("- a", id="not-a-mapping"),
        pytest.param("document: a", id="not-a-list"),
        pytest.param(
            "- &e {document: a, command: b, failures: [r], why: w}\n- *e", id="twice"
        ),
    ],
)
def test_a_malformed_accepted_entry_is_an_error(tmp_path: Path, entry: str) -> None:
    path = tmp_path / "accepted.yaml"
    path.write_text(entry, encoding="utf-8")
    with pytest.raises(AcceptedError):
        load_accepted(path)


def test_the_committed_list_is_valid() -> None:
    assert load_accepted(ROOT / consolidate.ACCEPTED)


@pytest.fixture
def corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """`main` over two real excerpts; Law 67/2020 also gets a command it
    cannot apply. Returns the output folder, holding an earlier build."""
    files = {L15: "15-2012-QH13.txt", L67: "67-2020-QH14.txt"}

    def lines(d: SimpleNamespace) -> list[list[str]]:
        out = (FIXTURES / "compound" / files[d.id]).read_text("utf-8").splitlines()
        if d.id == L67:
            out.insert(1, "1. Sửa đổi, bổ sung khoản 9 Điều 126 như sau: “9. Chín.”.")
        return [out]

    docs = [
        SimpleNamespace(id=i, effective_to=None, role="corpus", amends=None)
        for i in files
    ]
    monkeypatch.setattr(fetch, "load_manifest", lambda: docs)
    monkeypatch.setattr(text, "document_lines", lines)
    monkeypatch.setattr(consolidate, "ACCEPTED", tmp_path / "accepted.yaml")
    monkeypatch.setattr(consolidate, "OUT", tmp_path / "out")
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "15-2012-QH13.json").write_text("earlier build", "utf-8")
    return tmp_path / "out"


def _accept(path: Path, *entries: tuple[str, str, str]) -> None:
    rows = [
        f'- document: "{d}"\n  command: "{c}"\n  why: "test"\n  failures: ["{r}"]\n'
        for d, c, r in entries
    ]
    path.write_text("".join(rows) or "[]", encoding="utf-8")


STAGED = (
    L15,
    L15,
    (
        "staged date not a fixed day | "
        "Luật này có hiệu lực thi hành từ ngày 01 tháng 7 năm 2013, t"
        "rừ các quy định liên quan đến việc áp dụng các biện pháp xử "
        "lý hành chính do Tòa án nhân dân xem xét, quyết định thì có "
        "hiệu lực kể từ ngày 01 tháng 01 năm 2014."
    ),
)
MISSING = (
    L15,
    f"{L67}#D1.K1",
    "target not in force: ['15/2012/QH13#D126.K9'] | 9. Chín.",
)


def test_main_fails_loudly_and_keeps_the_earlier_build(
    corpus: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _accept(consolidate.ACCEPTED, STAGED)
    assert consolidate.main() == 1
    err = capsys.readouterr().err
    assert f"{L67}#D1.K1" in err and str(consolidate.ACCEPTED) in err
    assert [p.name for p in corpus.iterdir()] == ["15-2012-QH13.json"]
    assert (corpus / "15-2012-QH13.json").read_text("utf-8") == "earlier build"


def test_main_writes_when_every_failure_is_accepted(corpus: Path) -> None:
    _accept(consolidate.ACCEPTED, STAGED, MISSING)
    assert consolidate.main() == 0
    assert "D126.K4a" in (corpus / "15-2012-QH13.json").read_text("utf-8")


def test_validate_cli_passes_the_manifest_amends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from luatgt.ingest import validate as module

    seen: list[object] = []

    def fake(*args: object) -> tuple[dict[str, object], dict[str, object]]:
        seen.append(args[-1])
        return {"date": "d", "documents": {}, "spot_check": {"records": []}}, {}

    doc = SimpleNamespace(
        id="238", articles=1, effective_to=None, role="corpus", amends="168"
    )
    monkeypatch.setattr(fetch, "load_manifest", lambda: [doc])
    monkeypatch.setattr(text, "document_lines", lambda d: [[]])
    monkeypatch.setattr(module, "validate", fake)
    monkeypatch.setattr(module, "REVIEW", tmp_path / "review")
    monkeypatch.setattr(module, "REPORTS", tmp_path / "reports")
    assert module.main([]) == 0
    assert seen == [{"238": "168"}]


def test_validate_applies_a_decree_named_only_in_the_manifest() -> None:
    # 238/2026 titles name the Article ("... của Điều 6"), not 168/2024
    from luatgt.ingest.parse import parse

    d168, d238 = "168/2024/NĐ-CP", "238/2026/NĐ-CP"

    def read(rel: str) -> list[str]:
        return (FIXTURES / rel).read_text(encoding="utf-8").splitlines()

    parsed = {
        d168: parse([read("168-2024-ND-CP/articles52-55.txt")]),
        d238: parse([read("m4/238-2026-ND-CP.txt")]),
    }
    ends: dict[str, date | None] = {}
    without, _ = validate(parsed, {}, ends)
    report, _ = validate(parsed, {}, ends, amends={d238: d168})
    assert without["documents"][d168]["amendment_commands"] == 0
    assert report["documents"][d168]["amendment_commands"] > 0
