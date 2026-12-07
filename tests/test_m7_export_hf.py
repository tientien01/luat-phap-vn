"""M7 step 8: Hugging Face export of the v2 dataset (plan M7 step 8, decision #1)."""

import hashlib
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

# isort: split
from eval.export_hf import main as export_main
from eval.schema import dump_samples, load_samples
from tests.test_eval_split import BASE, D100, D168

REPO = "someone/LuatGT-TemporalQA"


def _pool() -> list:
    """Mixed dev/test pool, no clause shared across splits (6 samples, 2 colloquial)."""
    return [
        replace(BASE, id="A001", gold_provision_ids=(f"{D168}#D6.K4.b",)),
        replace(
            BASE,
            id="A002",
            style="colloquial",
            gold_provision_ids=(f"{D168}#D7.K4.b",),
        ),
        replace(
            BASE,
            id="C001",
            category="C",
            gold_provision_ids=(f"{D100}#D5.K3.a", f"{D168}#D9.K4.c"),
        ),
        replace(
            BASE,
            id="A003",
            split="test",
            gold_provision_ids=(f"{D168}#D8.K4.b",),
        ),
        replace(
            BASE,
            id="A004",
            split="test",
            style="colloquial",
            gold_provision_ids=(f"{D168}#D10.K4.b",),
        ),
        replace(
            BASE,
            id="E001",
            category="E",
            split="test",
            gold_provision_ids=(),
            vehicle_type=None,
        ),
    ]


def _export(
    tmp_path: Path, samples: list, out: Path | None = None
) -> tuple[int, Path, Path]:
    data = tmp_path / "v2.jsonl"
    dump_samples(samples, data)
    out = out or tmp_path / "hf"
    argv = [str(data), "--out", str(out), "--repo", REPO]
    return export_main(argv), out, data


def _front_matter(card: str) -> dict:
    assert card.startswith("---\n")
    block = card.split("---\n", 2)[1]
    return yaml.safe_load(block)


def test_split_files_are_the_dataset_subsets_in_order(tmp_path: Path) -> None:
    # plan step 8: data/dev.jsonl and data/test.jsonl, byte-identical to dump_samples
    pool = _pool()
    code, out, _ = _export(tmp_path, pool)
    assert code == 0
    for name in ("dev", "test"):
        subset = [s for s in pool if s.split == name]
        want = tmp_path / f"want-{name}.jsonl"
        dump_samples(subset, want)
        got = out / "data" / f"{name}.jsonl"
        assert got.read_bytes() == want.read_bytes()
        assert load_samples(got) == subset


def test_card_front_matter_declares_license_language_and_splits(
    tmp_path: Path,
) -> None:
    # decision #1: CC BY 4.0; plan step 8: configs map dev/test to data files
    _, out, _ = _export(tmp_path, _pool())
    meta = _front_matter((out / "README.md").read_text(encoding="utf-8"))
    assert meta["license"] == "cc-by-4.0"
    assert "vi" in meta["language"]
    assert meta["pretty_name"] == "LuatGT-TemporalQA"
    files = meta["configs"][0]["data_files"]
    paths = {f["split"]: f["path"] for f in files} if isinstance(files, list) else files
    assert paths == {"dev": "data/dev.jsonl", "test": "data/test.jsonl"}


def test_card_states_license_and_state_text_notice(tmp_path: Path) -> None:
    # decision #1: quoted legal text is official state text (IP Law Art. 15)
    _, out, _ = _export(tmp_path, _pool())
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "CC BY 4.0" in card
    assert "Article 15" in card


def test_card_records_sha256_of_the_input_file(tmp_path: Path) -> None:
    # plan step 8: the card pins the dataset version by hash
    _, out, data = _export(tmp_path, _pool())
    card = (out / "README.md").read_text(encoding="utf-8")
    assert hashlib.sha256(data.read_bytes()).hexdigest() in card


def test_card_lists_every_cited_legal_document(tmp_path: Path) -> None:
    # plan step 8: every document id cited in gold_provision_ids
    _, out, _ = _export(tmp_path, _pool())
    card = (out / "README.md").read_text(encoding="utf-8")
    assert D100 in card and D168 in card


def test_card_counts_follow_the_data(tmp_path: Path) -> None:
    # evaluation.md §11: per-split group counts and colloquial count from the data
    pool = _pool()
    _, out, _ = _export(tmp_path, pool)
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "6" in card and "2" in card  # total samples, colloquial samples
    more = pool + [
        replace(
            BASE,
            id=f"A9{i:02d}",
            style="colloquial",
            split="test",
            gold_provision_ids=(f"{D168}#D{20 + i}.K1",),
        )
        for i in range(11)
    ]
    _, out2, _ = _export(tmp_path, more, tmp_path / "hf2")
    card2 = (out2 / "README.md").read_text(encoding="utf-8")
    assert "17" in card2 and "13" in card2  # new total, new colloquial count
    assert card2 != card


def test_prints_the_upload_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # plan step 8: stdout carries the hf upload command for the given --repo
    _, out, _ = _export(tmp_path, _pool())
    assert f"hf upload {REPO} {out} --repo-type dataset" in capsys.readouterr().out


def test_missing_or_malformed_dataset_is_refused_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # plan step 8 refusals: DatasetError / OSError
    out = tmp_path / "hf"
    assert export_main([str(tmp_path / "nope.jsonl"), "--out", str(out)]) == 1
    assert capsys.readouterr().err
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json}\n", encoding="utf-8")
    assert export_main([str(bad), "--out", str(out)]) == 1
    assert capsys.readouterr().err
    assert not out.exists()


def test_a_split_without_samples_is_refused_and_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # plan step 8 refusals: dev or test empty
    only_dev = [s for s in _pool() if s.split == "dev"]
    code, out, _ = _export(tmp_path, only_dev)
    assert code == 1
    assert capsys.readouterr().err
    assert not out.exists()


def test_a_leak_is_refused_naming_the_clause(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # plan step 8 refusals: leaks(samples) non-empty; evaluation.md §11 splits
    pool = _pool()
    pool[3] = replace(pool[3], gold_provision_ids=(f"{D168}#D6.K4.c",))
    code, out, _ = _export(tmp_path, pool)
    assert code == 1
    assert f"{D168}#D6.K4" in capsys.readouterr().err
    assert not out.exists()


def test_rerun_replaces_stale_files_from_an_older_export(tmp_path: Path) -> None:
    # plan step 8: re-running overwrites a previous export
    out = tmp_path / "hf"
    (out / "data").mkdir(parents=True)
    (out / "data" / "dev.jsonl").write_text("stale\n", encoding="utf-8")
    (out / "README.md").write_text("stale\n", encoding="utf-8")
    pool = _pool()
    code, _, _ = _export(tmp_path, pool, out)
    assert code == 0
    dev = [s for s in pool if s.split == "dev"]
    assert load_samples(out / "data" / "dev.jsonl") == dev
    assert (out / "README.md").read_text(encoding="utf-8").startswith("---\n")
    code, _, _ = _export(tmp_path, pool, out)
    assert code == 0
