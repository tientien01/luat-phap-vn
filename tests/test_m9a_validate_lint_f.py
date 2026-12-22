"""M9a step 1: validate and lint rules for group F (contract sections 5 and 6).

Sources: docs/product/evaluation.md section 11.6 (80 questions, 40 dev / 40
test; fines checked against the official text), the F contract sections 5-6.
"""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.gold_total import GoldRow
from eval.lint_dataset import main as lint_main
from eval.schema import Sample, dump_samples
from eval.validate_dataset import count_problems, parse_counts, validate
from luatgt.ingest.consolidate import Version
from tests.test_m9a_schema_f import AS_OF, D168, f_sample

CURRENT = date(2026, 12, 23)
D100 = "100/2019/NĐ-CP"
GA = GoldRow(f"{D168}#D7.K4.a", 4_000_000, 6_000_000, 4, None, None)
GB = GoldRow(f"{D168}#D6.K3.a", 800_000, 1_000_000, 2, None, None)


def _version(pid: str, start: date, end: date | None = None) -> Version:
    return Version(pid, "", "text", start, end, None)


CORPUS = {
    GA.provision_id: [_version(GA.provision_id, date(2025, 1, 1))],
    GB.provision_id: [_version(GB.provision_id, date(2025, 1, 1))],
}


def _per_sample(problems: list[str], sid: str) -> list[str]:
    return [p for p in problems if p.startswith(sid)]


def test_rule_2_accepts_a_version_valid_at_as_of() -> None:
    s = f_sample((GA, GB))
    assert _per_sample(validate([s], CORPUS, CURRENT), "F001") == []


def test_rule_2_flags_a_row_without_a_version_valid_at_as_of() -> None:
    # group C may use past ids; group F may not
    s = f_sample((GA, GB), as_of=date(2025, 3, 10))
    late = {**CORPUS, GA.provision_id: [_version(GA.provision_id, date(2026, 1, 1))]}
    problems = _per_sample(validate([s], late, CURRENT), "F001")
    assert any(GA.provision_id in p and "no version valid at" in p for p in problems)
    assert not any(GB.provision_id in p for p in problems)


def test_rule_2_flags_a_row_missing_from_the_corpus() -> None:
    s = f_sample((GA, GB))
    problems = _per_sample(
        validate([s], {GA.provision_id: CORPUS[GA.provision_id]}, CURRENT), "F001"
    )
    assert any(GB.provision_id in p and "not in corpus" in p for p in problems)


def _f_batch(n: int, n_test: int) -> list[Sample]:
    return [
        replace(
            f_sample((GA, GB), sid=f"F{i:03d}"),
            split="test" if i <= n_test else "dev",
            style="colloquial",
        )
        for i in range(1, n + 1)
    ]


def _group_f(samples: list[Sample]) -> list[str]:
    return [p for p in validate(samples, CORPUS, CURRENT) if "group F" in p]


@pytest.mark.parametrize("n,n_test", [(6, 3), (10, 5), (80, 40)])
def test_rule_5_f_wants_exactly_half_in_test(n: int, n_test: int) -> None:
    assert _group_f(_f_batch(n, n_test)) == []


@pytest.mark.parametrize(
    "n,n_test",
    [(6, 2), (6, 4), (10, 4), (10, 6), (80, 39), (80, 41)],
)
def test_rule_5_f_off_by_one_is_a_problem(n: int, n_test: int) -> None:
    # group A-E allow round(n / 3) +- 1; F allows no slack
    (problem,) = _group_f(_f_batch(n, n_test))
    assert f"group F has {n_test} test samples" in problem


def test_rule_5_for_other_groups_is_unchanged() -> None:
    a = [
        Sample(
            f"A{i:03d}",
            "q?",
            AS_OF,
            (GA.provision_id,),
            "a",
            "A",
            "car",
            "test" if i <= 4 else "dev",
            "colloquial",
        )
        for i in range(1, 13)
    ]
    assert [p for p in validate(a, CORPUS, CURRENT) if "group A" in p] == []


def test_parse_counts_and_count_problems_accept_f() -> None:
    assert parse_counts("A=100,F=80") == {"A": 100, "F": 80}
    assert count_problems(_f_batch(80, 40), {"F": 80}) == []
    assert count_problems(_f_batch(79, 40), {"F": 80}) == [
        "dataset: group F has 79 samples, want 80"
    ]


# --- lint -------------------------------------------------------------------


def _unit(
    pid: str,
    doc: str,
    art: str,
    cl: str | None,
    pt: str | None,
    parent: str | None,
    text: str,
) -> dict[str, object]:
    return {
        "id": pid,
        "document_id": doc,
        "article": art,
        "clause": cl,
        "point": pt,
        "parent_id": parent,
        "heading": "",
        "text": text,
    }


def _ver(pid: str, content: str, start: str, end: str | None) -> dict[str, object]:
    return {
        "provision_id": pid,
        "heading": "",
        "content": content,
        "valid_from": start,
        "valid_to": end,
        "amended_by": None,
    }


def _lint_corpus(root: Path) -> Path:
    folder = root / "consolidated"
    folder.mkdir()
    d168 = {
        "document_id": D168,
        "provisions": [
            _unit(f"{D168}#D7", D168, "7", None, None, None, ""),
            _unit(
                f"{D168}#D7.K4",
                D168,
                "7",
                "4",
                None,
                f"{D168}#D7",
                "Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với người điều khiển xe:",
            ),
            _unit(
                f"{D168}#D7.K4.a", D168, "7", "4", "a", f"{D168}#D7.K4", "Vượt đèn đỏ;"
            ),
            _unit(
                f"{D168}#D7.K4.b",
                D168,
                "7",
                "4",
                "b",
                f"{D168}#D7.K4",
                "Đi ngược chiều;",
            ),
            _unit(f"{D168}#D6", D168, "6", None, None, None, ""),
            _unit(
                f"{D168}#D6.K3",
                D168,
                "6",
                "3",
                None,
                f"{D168}#D6",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
            ),
            _unit(
                f"{D168}#D6.K3.a",
                D168,
                "6",
                "3",
                "a",
                f"{D168}#D6.K3",
                "Không thắt dây an toàn;",
            ),
        ],
        "versions": [
            _ver(f"{D168}#D7", "", "2025-01-01", None),
            _ver(
                f"{D168}#D7.K4",
                "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người điều khiển xe:",
                "2025-01-01",
                "2026-08-15",
            ),
            _ver(
                f"{D168}#D7.K4",
                "Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với người điều khiển xe:",
                "2026-08-15",
                None,
            ),
            _ver(f"{D168}#D7.K4.a", "Vượt đèn đỏ;", "2025-01-01", None),
            _ver(f"{D168}#D7.K4.b", "Đi ngược chiều;", "2025-01-01", None),
            _ver(f"{D168}#D6", "", "2025-01-01", None),
            _ver(
                f"{D168}#D6.K3",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
                "2025-01-01",
                None,
            ),
            _ver(f"{D168}#D6.K3.a", "Không thắt dây an toàn;", "2025-01-01", None),
        ],
        "problems": [],
    }
    d100 = {
        "document_id": D100,
        "provisions": [
            _unit(f"{D100}#D5", D100, "5", None, None, None, ""),
            _unit(
                f"{D100}#D5.K3",
                D100,
                "5",
                "3",
                None,
                f"{D100}#D5",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
            ),
            _unit(
                f"{D100}#D5.K3.b",
                D100,
                "5",
                "3",
                "b",
                f"{D100}#D5.K3",
                "Không thắt dây an toàn;",
            ),
            _unit(
                f"{D100}#D5.K4",
                D100,
                "5",
                "4",
                None,
                f"{D100}#D5",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
            ),
            _unit(
                f"{D100}#D5.K4.c",
                D100,
                "5",
                "4",
                "c",
                f"{D100}#D5.K4",
                "Dừng xe, đỗ xe trên cầu;",
            ),
        ],
        "versions": [
            _ver(f"{D100}#D5", "", "2020-01-01", "2025-01-01"),
            _ver(
                f"{D100}#D5.K3",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
                "2020-01-01",
                "2025-01-01",
            ),
            _ver(
                f"{D100}#D5.K3.b", "Không thắt dây an toàn;", "2020-01-01", "2025-01-01"
            ),
            _ver(
                f"{D100}#D5.K4",
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe:",
                "2020-01-01",
                "2025-01-01",
            ),
            _ver(
                f"{D100}#D5.K4.c",
                "Dừng xe, đỗ xe trên cầu;",
                "2020-01-01",
                "2025-01-01",
            ),
        ],
        "problems": [],
    }
    for doc in (d168, d100):
        name = str(doc["document_id"]).replace("/", "-").replace("Đ", "D") + ".json"
        (folder / name).write_text(
            json.dumps(doc, ensure_ascii=False), encoding="utf-8"
        )
    return folder


def _flags(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    *samples: Sample,
    accepted: str | None = None,
) -> tuple[int, set[tuple[str, str]]]:
    """Run eval/lint_dataset.py main on a tiny corpus; (exit code, flags)."""
    tmp_path.mkdir(exist_ok=True)
    data = tmp_path / "set.jsonl"
    dump_samples(samples, data)
    acc = tmp_path / "accepted.txt"
    if accepted is not None:
        acc.write_text(accepted, encoding="utf-8")
    argv = [str(data), "--corpus", str(_lint_corpus(tmp_path)), "--accepted", str(acc)]
    code = lint_main(argv)
    pairs = set()
    for line in capsys.readouterr().err.splitlines():
        sid, _, rest = line.partition(" ")
        pairs.add((sid, rest.partition(":")[0]))
    return code, pairs


A_ROW = GoldRow(f"{D168}#D7.K4.a", 4_000_000, 6_000_000, 4, None, None)
B_ROW = GoldRow(f"{D168}#D6.K3.a", 800_000, 1_000_000, 2, None, None)


def test_clean_f_sample_has_no_flag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, flags = _flags(tmp_path, capsys, f_sample((A_ROW, B_ROW)))
    assert (code, flags) == (0, set())


def test_f_amount_flags_a_fine_absent_from_the_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wrong = GoldRow(A_ROW.provision_id, 4_000_000, 6_500_000, 4, None, None)
    code, flags = _flags(tmp_path, capsys, f_sample((wrong, B_ROW)))
    assert code == 1
    assert flags == {("F001", "F-amount")}


def test_f_amount_reads_the_version_valid_at_as_of(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # 5.000.000-7.000.000 is the clause text from 2026-08-15 on, not on 2025-03-10
    later = GoldRow(A_ROW.provision_id, 5_000_000, 7_000_000, 4, None, None)
    code, flags = _flags(tmp_path, capsys, f_sample((later, B_ROW), as_of=AS_OF))
    assert code == 1 and flags == {("F001", "F-amount")}
    ok = f_sample((later, B_ROW), as_of=date(2026, 9, 1))
    assert _flags(tmp_path / "second", capsys, ok) == (0, set())


def test_f_amount_can_be_accepted_like_any_flag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wrong = GoldRow(A_ROW.provision_id, 4_000_000, 6_500_000, 4, None, None)
    code, flags = _flags(
        tmp_path, capsys, f_sample((wrong, B_ROW)), accepted="F001 F-amount # checked\n"
    )
    assert code == 0 and flags == set()


def test_f_dup_clause_flags_two_rows_of_one_clause(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    same_clause = GoldRow(f"{D168}#D7.K4.b", 4_000_000, 6_000_000, 4, None, None)
    code, flags = _flags(tmp_path, capsys, f_sample((A_ROW, same_clause)))
    assert code == 1
    assert flags == {("F001", "F-dup-clause")}


def test_f_points_before_2025_flags_points_on_an_old_date(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = (
        GoldRow(f"{D100}#D5.K3.b", 800_000, 1_000_000, 2, None, None),
        GoldRow(f"{D100}#D5.K4.c", 800_000, 1_000_000, None, None, None),
    )
    code, flags = _flags(tmp_path, capsys, f_sample(old, as_of=date(2024, 6, 1)))
    assert code == 1
    assert flags == {("F001", "F-points-before-2025")}


def test_f_before_2025_without_points_is_clean(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    old = (
        GoldRow(f"{D100}#D5.K3.b", 800_000, 1_000_000, None, None, None),
        GoldRow(f"{D100}#D5.K4.c", 800_000, 1_000_000, None, None, None),
    )
    assert _flags(tmp_path, capsys, f_sample(old, as_of=date(2024, 6, 1))) == (0, set())
