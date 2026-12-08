"""M7 steps 2-3: dataset v2 tooling (keep splits, counts, exclude, base)."""

from dataclasses import replace
from pathlib import Path

import pytest

# isort: split
from eval.build_dataset import main as build_main
from eval.draft import COUNTS as DEFAULT_COUNTS
from eval.draft import draft, load_provisions
from eval.draft import main as draft_main
from eval.schema import Sample, dump_samples, load_samples
from eval.split import main as split_main
from eval.split import split, targets
from eval.validate_dataset import load_corpus
from eval.validate_dataset import main as validate_main

# isort: split
from luatgt.llm import FakeChat
from tests.test_eval_draft import CURRENT, D168, _corpus, _reply
from tests.test_eval_split import BASE

ZERO = {g: 0 for g in DEFAULT_COUNTS}


def _a(i: int, clause: int | None = None, **over: object) -> Sample:
    c = clause or i
    return replace(  # type: ignore[arg-type]
        BASE, id=f"A{i:03d}", gold_provision_ids=(f"{D168}#D{c}.K4.b",), **over
    )


def _v1() -> list[Sample]:
    """Ten A samples, own clauses; A001-A004 dev, A005-A006 test."""
    return [_a(i, split="test" if i in (5, 6) else "dev") for i in range(1, 11)]


def _keep(v1: list[Sample]) -> dict[str, str]:
    return {s.id: s.split for s in v1}


def _new() -> list[Sample]:
    """Two A samples on fresh clauses, one citing a dev clause, one a test clause."""
    return [
        _a(11),
        _a(12),
        _a(13, clause=1),  # clause of A001 (dev)
        _a(14, clause=5),  # clause of A005 (test)
    ]


# --- 1-3: split(keep=...) -------------------------------------------------------


def test_split_keep_pins_ids_and_their_families() -> None:
    # contract 1
    v1 = _v1()
    pool = v1 + _new()
    seed = next(s for s in range(200) if split(pool, s, keep=_keep(v1)) is not None)
    out = split(pool, seed, keep=_keep(v1))
    assert out is not None
    by = {s.id: s.split for s in out}
    assert {i: by[i] for i in _keep(v1)} == _keep(v1)
    assert by["A013"] == "dev" and by["A014"] == "test"
    assert [s.id for s in out] == [s.id for s in pool]


def test_split_without_keep_is_unchanged() -> None:
    # contract 1
    pool = _v1() + _new()
    assert split(pool, 3) == split(pool, 3, keep=None)


def test_split_keep_conflict_names_the_new_sample() -> None:
    # contract 2
    v1 = _v1()
    bad = replace(_a(15), gold_provision_ids=(f"{D168}#D1.K4.b", f"{D168}#D5.K4.b"))
    with pytest.raises(ValueError, match="A015"):
        split(v1 + [bad], 0, keep=_keep(v1))


def test_split_keep_counts_toward_targets_over_all_samples() -> None:
    # contract 3
    v1 = _v1()
    pool = v1 + _new()
    want = targets(pool)["A"]
    assert want == round(len(pool) / 3)
    outs = [split(pool, s, keep=_keep(v1)) for s in range(200)]
    good = [o for o in outs if o is not None]
    assert good
    for out in good:
        n = sum(s.split == "test" for s in out)
        assert abs(n - want) <= 1


# --- 4: split CLI -----------------------------------------------------------------


def test_split_cli_keeps_v1_splits(tmp_path: Path) -> None:
    # contract 4
    v1 = _v1()
    v1_path, v2_path = tmp_path / "v1.jsonl", tmp_path / "v2.jsonl"
    dump_samples(v1, v1_path)
    dump_samples(v1 + _new(), v2_path)
    assert split_main([str(v2_path), "--keep", str(v1_path)]) == 0
    got = {s.id: s.split for s in load_samples(v2_path)}
    assert {i: got[i] for i in _keep(v1)} == _keep(v1)


def test_split_cli_conflict_returns_1_and_leaves_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # contract 4
    v1 = _v1()
    bad = replace(_a(15), gold_provision_ids=(f"{D168}#D1.K4.b", f"{D168}#D5.K4.b"))
    v1_path, v2_path = tmp_path / "v1.jsonl", tmp_path / "v2.jsonl"
    dump_samples(v1, v1_path)
    dump_samples(v1 + [bad], v2_path)
    before = v2_path.read_bytes()
    assert split_main([str(v2_path), "--keep", str(v1_path)]) == 1
    assert "A015" in capsys.readouterr().err
    assert v2_path.read_bytes() == before


# --- 5: validator counts ----------------------------------------------------------


def test_count_problems_exact_format() -> None:
    # contract 5
    from eval.validate_dataset import count_problems  # new: fail per test

    samples = [_a(i) for i in range(1, 4)]
    assert count_problems(samples, {"A": 3}) == []
    assert count_problems(samples, {"A": 4, "B": 0}) == [
        "dataset: group A has 3 samples, want 4"
    ]


def test_validator_cli_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # contract 5
    path = tmp_path / "d.jsonl"
    dump_samples([_a(1)], path)
    base = [str(path), "--current", "2026-12-02"]
    base += ["--corpus", "tests/fixtures/eval/consolidated"]
    validate_main(base)
    assert "want" not in capsys.readouterr().err
    assert validate_main([*base, "--counts", "A=2,B=0,C=0,D=0,E=0"]) == 1
    assert "dataset: group A has 1 samples, want 2" in capsys.readouterr().err


@pytest.mark.parametrize("bad", ["A", "A=x", "Z=1", "A=1,B"])
def test_validator_cli_malformed_counts_is_argparse_error(
    tmp_path: Path, bad: str
) -> None:
    # contract 5
    path = tmp_path / "d.jsonl"
    dump_samples([_a(1)], path)
    with pytest.raises(SystemExit) as e:
        validate_main([str(path), "--current", "2026-12-02", "--counts", bad])
    assert e.value.code == 2


# --- 6-7: draft exclude / counts -----------------------------------------------------


def _draft_a(tmp_path: Path, exclude: list[Sample], n: int = 1) -> tuple[list, list]:
    folder = _corpus(tmp_path)
    return draft(
        load_provisions(folder),
        load_corpus(folder),
        CURRENT,
        FakeChat(_reply),
        counts={**ZERO, "A": n},
        exclude=exclude,
    )


def test_draft_exclude_skips_gold_and_continues_numbering(tmp_path: Path) -> None:
    # contract 6
    ex = [_a(1), _a(2), _a(3, clause=6)]  # A003 gold = D168#D6.K4.b
    drafts, problems = _draft_a(tmp_path, ex)
    assert problems == []
    (d,) = drafts
    assert d.sample.id == "A004"
    assert d.sample.gold_provision_ids == (f"{D168}#D6.K4.c",)


def test_draft_exclude_of_other_group_does_not_affect_a(tmp_path: Path) -> None:
    # contract 6
    ex = [replace(_a(7, clause=6), id="B007", category="B")]
    drafts, problems = _draft_a(tmp_path, ex, n=2)
    assert problems == []
    assert sorted(d.sample.id for d in drafts) == ["A001", "A002"]


def test_draft_exclude_all_candidates_reports_short_pool(tmp_path: Path) -> None:
    # contract 6
    ex = [
        _a(1, clause=6),
        replace(_a(2, clause=6), gold_provision_ids=(f"{D168}#D6.K4.c",)),
    ]
    drafts, problems = _draft_a(tmp_path, ex)
    assert drafts == [] and problems


def test_draft_cli_counts_and_exclude(tmp_path: Path) -> None:
    # contract 7
    ex_path = tmp_path / "v1.jsonl"
    dump_samples([_a(1, clause=6)], ex_path)
    out = tmp_path / "drafts"
    argv = ["--current", "2026-12-02", "--corpus", str(_corpus(tmp_path))]
    argv += ["--out", str(out), "--counts", "A=1", "--exclude", str(ex_path)]
    assert draft_main(argv, FakeChat(_reply)) == 0
    (s,) = load_samples(out / "drafts.jsonl")  # B-E named nowhere: 0 drafts
    assert (s.id, s.category) == ("A002", "A")
    assert s.gold_provision_ids == (f"{D168}#D6.K4.c",)
    assert str(ex_path) in (out / "review.md").read_text(encoding="utf-8")


# --- 8: build --base -------------------------------------------------------------------


def _drafts_dir(tmp_path: Path, ids: list[int]) -> Path:
    folder = tmp_path / "drafts"
    folder.mkdir()
    dump_samples([_a(i) for i in ids], folder / "drafts.jsonl")
    sheet = "".join(f"## A{i:03d}\n\n- [x] giữ  [ ] sửa  [ ] bỏ\n\n" for i in ids)
    (folder / "review.md").write_text(sheet, encoding="utf-8")
    return folder


def test_build_base_prepends_base_unchanged(tmp_path: Path) -> None:
    # contract 8
    base = [_a(2, split="test"), _a(1, split="dev")]  # order is not by id
    base_path, out = tmp_path / "base.jsonl", tmp_path / "out.jsonl"
    dump_samples(base, base_path)
    folder = _drafts_dir(tmp_path, [3])
    argv = ["--drafts", str(folder), "--out", str(out), "--base", str(base_path)]
    assert build_main(argv) == 0
    got = load_samples(out)
    assert got[:2] == base
    assert [(s.id, s.split) for s in got[2:]] == [("A003", "dev")]


def test_build_base_id_collision_exits_1_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # contract 8
    base_path, out = tmp_path / "base.jsonl", tmp_path / "out.jsonl"
    dump_samples([_a(1), _a(3)], base_path)
    folder = _drafts_dir(tmp_path, [3, 4])
    argv = ["--drafts", str(folder), "--out", str(out), "--base", str(base_path)]
    assert build_main(argv) == 1
    assert "A003" in capsys.readouterr().err
    assert not out.exists()
