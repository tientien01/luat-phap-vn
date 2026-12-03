"""Dataset validator tests: validate rules 1-5, load_corpus, main (plan M3)."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.schema import Sample, dump_samples
from eval.validate_dataset import load_corpus, main, validate

# isort: split
from luatgt.ingest.consolidate import Version

D100 = "100/2019/NĐ-CP"
P_OLD = f"{D100}#D6.K4"  # changed on 2022-01-01
P_SAME = f"{D100}#D6.K1"  # never changed
P_GONE = f"{D100}#D6.K9"  # repealed on 2022-01-01
CURRENT = date(2025, 1, 1)

CORPUS: dict[str, list[Version]] = {
    P_OLD: [
        Version(
            P_OLD,
            "",
            "Phạt tiền từ 600.000 đồng",
            date(2020, 1, 1),
            date(2022, 1, 1),
            None,
        ),
        Version(P_OLD, "", "Phạt tiền từ 800.000 đồng", date(2022, 1, 1), None, "x"),
    ],
    P_SAME: [Version(P_SAME, "", "Phạt cảnh cáo", date(2020, 1, 1), None, None)],
    P_GONE: [
        Version(P_GONE, "", "Bị bãi bỏ sau", date(2020, 1, 1), date(2022, 1, 1), None)
    ],
}


def _s(id: str = "q1", **over: object) -> Sample:
    base = Sample(
        id=id,
        question="Câu hỏi?",
        as_of=date(2024, 1, 1),
        gold_provision_ids=(P_SAME,),
        gold_answer="Phạt cảnh cáo",
        category="A",
        vehicle_type=None,
        split="dev",
        style="colloquial",
    )
    return replace(base, **over)  # type: ignore[arg-type]


def _sample_problems(problems: list[str], sid: str) -> bool:
    return bool(problems) and all(p.startswith(sid) for p in problems)


def test_valid_sample_has_no_problems() -> None:
    assert validate([_s()], CORPUS, CURRENT) == []


def test_rule1_gold_id_missing_from_corpus() -> None:
    problems = validate([_s(gold_provision_ids=(f"{D100}#D99",))], CORPUS, CURRENT)
    assert _sample_problems(problems, "q1")


def test_rule2_gold_id_without_version_at_as_of() -> None:
    sample = _s(gold_provision_ids=(P_GONE,), as_of=date(2023, 1, 1))
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule2_valid_from_is_inclusive() -> None:
    sample = _s(gold_provision_ids=(P_SAME,), as_of=date(2020, 1, 1))
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule2_valid_to_is_exclusive() -> None:
    sample = _s(gold_provision_ids=(P_GONE,), as_of=date(2022, 1, 1))
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule2_before_first_version() -> None:
    sample = _s(gold_provision_ids=(P_SAME,), as_of=date(2019, 12, 31))
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule3_group_b_changed_content_passes() -> None:
    sample = _s(category="B", gold_provision_ids=(P_OLD,), as_of=date(2021, 1, 1))
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule3_group_b_no_version_at_current_passes() -> None:
    sample = _s(category="B", gold_provision_ids=(P_GONE,), as_of=date(2021, 1, 1))
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule3_group_b_one_changed_id_is_enough() -> None:
    sample = _s(
        category="B", gold_provision_ids=(P_SAME, P_OLD), as_of=date(2021, 1, 1)
    )
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule3_group_b_unchanged_content_is_a_problem() -> None:
    sample = _s(category="B", gold_provision_ids=(P_SAME,), as_of=date(2021, 1, 1))
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule3_group_b_as_of_not_before_current_is_a_problem() -> None:
    sample = _s(category="B", gold_provision_ids=(P_OLD,), as_of=CURRENT)
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule3_applies_only_to_group_b() -> None:
    sample = _s(category="C", gold_provision_ids=(P_SAME,), as_of=date(2021, 1, 1))
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule2_group_c_past_period_id_passes_with_one_valid_at_as_of() -> None:
    # a cross-period question cites the repealed provision and the current one
    sample = _s(category="C", gold_provision_ids=(P_GONE, P_SAME), as_of=CURRENT)
    assert validate([sample], CORPUS, CURRENT) == []


def test_rule2_group_c_needs_one_id_valid_at_as_of() -> None:
    sample = _s(category="C", gold_provision_ids=(P_GONE,), as_of=CURRENT)
    assert _sample_problems(validate([sample], CORPUS, CURRENT), "q1")


def test_rule4_colloquial_share_below_20_percent() -> None:
    samples = [_s(f"q{i}", style="legal") for i in range(5)]
    problems = validate(samples, CORPUS, CURRENT)
    assert problems and all(p.startswith("dataset:") for p in problems)


def test_rule4_colloquial_share_of_exactly_20_percent_passes() -> None:
    samples = [_s("q0", style="legal", split="test")]  # rule 5: 1 test of 5
    samples += [_s(f"q{i}", style="legal") for i in range(1, 4)] + [_s("q4")]
    assert validate(samples, CORPUS, CURRENT) == []


def test_rule5_test_count_far_from_a_third() -> None:
    samples = [_s(f"q{i}", split="dev") for i in range(6)]  # round(6/3)=2, test 0
    problems = validate(samples, CORPUS, CURRENT)
    assert problems and all(p.startswith("dataset:") for p in problems)


@pytest.mark.parametrize("n_test", [1, 2, 3])
def test_rule5_test_count_within_one_passes(n_test: int) -> None:
    samples = [_s(f"q{i}", split="test" if i < n_test else "dev") for i in range(6)]
    assert validate(samples, CORPUS, CURRENT) == []


def test_rule5_is_per_group() -> None:
    a = [_s(f"a{i}", split="test" if i < 2 else "dev") for i in range(6)]
    c = [_s(f"c{i}", category="C", split="dev") for i in range(6)]
    problems = validate(a + c, CORPUS, CURRENT)
    assert problems and all(p.startswith("dataset:") for p in problems)


def _corpus_dir(tmp_path: Path) -> Path:
    folder = tmp_path / "consolidated"
    folder.mkdir()
    payload = {
        "document_id": D100,
        "provisions": [
            {
                "id": P_OLD,
                "document_id": D100,
                "article": "6",
                "clause": "4",
                "point": None,
                "parent_id": f"{D100}#D6",
                "heading": "",
                "text": "Phạt tiền từ 600.000 đồng",
            }
        ],
        "versions": [
            {
                "provision_id": P_OLD,
                "heading": "",
                "content": "Phạt tiền từ 600.000 đồng",
                "valid_from": "2020-01-01",
                "valid_to": "2022-01-01",
                "amended_by": None,
            },
            {
                "provision_id": P_OLD,
                "heading": "",
                "content": "Phạt tiền từ 800.000 đồng",
                "valid_from": "2022-01-01",
                "valid_to": None,
                "amended_by": "123/2021/NĐ-CP#D2.K3",
            },
        ],
        "problems": [],
    }
    (folder / "100-2019-ND-CP.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return folder


def test_load_corpus_reads_versions_with_dates(tmp_path: Path) -> None:
    corpus = load_corpus(_corpus_dir(tmp_path))
    assert set(corpus) == {P_OLD}
    got = sorted(corpus[P_OLD], key=lambda v: v.valid_from)
    assert got == [
        Version(
            P_OLD,
            "",
            "Phạt tiền từ 600.000 đồng",
            date(2020, 1, 1),
            date(2022, 1, 1),
            None,
        ),
        Version(
            P_OLD,
            "",
            "Phạt tiền từ 800.000 đồng",
            date(2022, 1, 1),
            None,
            "123/2021/NĐ-CP#D2.K3",
        ),
    ]


def _dataset(tmp_path: Path, *samples: Sample) -> Path:
    path = tmp_path / "set.jsonl"
    dump_samples(samples, path)
    return path


def _argv(path: Path, corpus: Path) -> list[str]:
    return [str(path), "--current", "2025-01-01", "--corpus", str(corpus)]


def test_main_exit_0_when_valid(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus = _corpus_dir(tmp_path)
    path = _dataset(tmp_path, _s(gold_provision_ids=(P_OLD,)))
    assert main(_argv(path, corpus)) == 0
    out, err = capsys.readouterr()
    assert len(out.strip().splitlines()) == 1
    assert err == ""


def test_main_exit_1_and_problems_on_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus = _corpus_dir(tmp_path)
    path = _dataset(tmp_path, _s("bad-1", gold_provision_ids=(f"{D100}#D99",)))
    assert main(_argv(path, corpus)) == 1
    out, err = capsys.readouterr()
    assert "bad-1" in err
    assert len(out.strip().splitlines()) == 1


def test_main_exit_1_on_dataset_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus = _corpus_dir(tmp_path)
    path = tmp_path / "broken.jsonl"
    path.write_text("{not json\n", encoding="utf-8")
    assert main(_argv(path, corpus)) == 1
    assert f"{path}:1" in capsys.readouterr().err
