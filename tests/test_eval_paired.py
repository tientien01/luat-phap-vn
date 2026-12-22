"""Acceptance tests for paired comparisons in M4 step 2."""

import json
import re
from importlib import import_module
from pathlib import Path

import pytest

# isort: split
from eval import report
from eval.metrics import ci

SLICES = ("A", "B", "C", "D", "E", "F", "colloquial", "all")
BASE_RUN_ID = "B1-dev-20261203T000000Z"
RUN_FILES = ("run.json", "results.jsonl", "summary.json", "report.md")


@pytest.mark.parametrize(
    "run,base,expected",
    [
        pytest.param((0.25, 1.0), (0.5, 0.25), (0.25, -0.25, 0.75), id="percentile-ci"),
        pytest.param((0.25, 1.0), (0.25, 1.0), (0.0, 0.0, 0.0), id="identical"),
        pytest.param((0.25, 1.0), (0.0, 0.75), (0.25, 0.25, 0.25), id="constant-shift"),
    ],
)
def test_paired_bootstrap_diff(
    run: tuple[float, ...], base: tuple[float, ...], expected: tuple[float, ...]
) -> None:
    # SPEC §11.4; M4 plan step 2 and Decisions; task card criterion 4.
    result = ci.paired_bootstrap_diff(run, base, n_resamples=1000, seed=7, level=0.95)
    assert result == pytest.approx(expected)
    assert result == ci.paired_bootstrap_diff(
        run, base, n_resamples=1000, seed=7, level=0.95
    )


@pytest.mark.parametrize(
    "run,base",
    [pytest.param([], [], id="empty"), pytest.param([0.0], [0.0, 1.0], id="unequal")],
)
def test_paired_bootstrap_diff_rejects_invalid_lengths(
    run: list[float], base: list[float]
) -> None:
    # M4 plan step 2; task card criterion 4 and paired_bootstrap_diff contract.
    with pytest.raises(ValueError):
        ci.paired_bootstrap_diff(run, base)


def _row(
    sample_id: str,
    category: str,
    style: str,
    fine_accuracy: float | None,
    citation_recall: float | None = None,
) -> dict[str, object]:
    return {
        "id": sample_id,
        "category": category,
        "style": style,
        "scores": {"fine_accuracy": fine_accuracy, "citation_recall": citation_recall},
    }


def test_paired_summary_pairs_by_id_and_slices_complete_scores() -> None:
    # SPEC §11.4; M4 plan step 2 and Decisions; task card criterion 5.
    run = [
        _row("first-a", "A", "colloquial", 0.75),
        _row("second-a", "A", "legal", 1.0, 0.25),
        _row("first-b", "B", "colloquial", 0.25, 0.0),
        _row("first-c", "C", "legal", None),
        _row("run-only", "D", "colloquial", 1.0, 1.0),
    ]
    base = [
        _row("first-b", "B", "colloquial", 0.75),
        _row("second-a", "A", "legal", 0.5, 0.5),
        _row("first-a", "A", "colloquial", 0.25, 1.0),
        _row("first-c", "C", "legal", 1.0),
        _row("base-only", "E", "colloquial", 1.0, 1.0),
    ]

    summary = report.paired_summary(run, base, seed=7)

    assert summary["A"]["fine_accuracy"] == {
        "n": 2,
        "point": 0.5,
        "low": 0.5,
        "high": 0.5,
    }
    assert summary["B"]["fine_accuracy"] == {
        "n": 1,
        "point": -0.5,
        "low": -0.5,
        "high": -0.5,
    }
    assert summary["A"]["citation_recall"] == {
        "n": 1,
        "point": -0.25,
        "low": -0.25,
        "high": -0.25,
    }
    assert summary["all"]["citation_recall"] == summary["A"]["citation_recall"]
    assert summary["all"]["fine_accuracy"]["n"] == 3
    assert summary["all"]["fine_accuracy"]["point"] == pytest.approx(1 / 6)
    assert summary["colloquial"]["fine_accuracy"]["n"] == 2
    assert summary["colloquial"]["fine_accuracy"]["point"] == 0.0
    for slice_name in ("B", "C", "D", "E", "colloquial"):
        assert "citation_recall" not in summary.get(slice_name, {})
    for slice_name in ("C", "D", "E"):
        assert "fine_accuracy" not in summary.get(slice_name, {})


def _write_run(folder: Path, run_id: str, fine_accuracy: float) -> None:
    folder.mkdir()
    record = {
        "run_id": run_id,
        "split": "dev",
        "dataset_sha256": "a" * 64,
        "current": "2026-12-02",
    }
    row = _row("sample-a", "A", "colloquial", fine_accuracy)
    (folder / "run.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    (folder / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (folder / "summary.json").write_text('{ "A": {} }\n', encoding="utf-8")
    (folder / "report.md").write_text(f"# {run_id}\n", encoding="utf-8")


@pytest.fixture
def run_dirs(tmp_path: Path) -> tuple[Path, Path]:
    run_dir = tmp_path / "run-folder"
    base_dir = tmp_path / "base-folder"
    _write_run(run_dir, "E3-dev-20261203T000000Z", 0.75)
    _write_run(base_dir, BASE_RUN_ID, 0.25)
    return run_dir, base_dir


def test_compare_writes_paired_reports_and_preserves_inputs(
    run_dirs: tuple[Path, Path],
) -> None:
    # SPEC §11.4; M4 Decisions; task card criterion 6 and compare CLI contract.
    run_dir, base_dir = run_dirs
    original_files = {
        folder / name: (folder / name).read_bytes()
        for folder in run_dirs
        for name in RUN_FILES
    }

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 0

    output = run_dir / f"paired-vs-{base_dir.name}"
    summary = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    expected_cell = {"n": 1, "point": 0.5, "low": 0.5, "high": 0.5}
    for slice_name in ("A", "colloquial", "all"):
        assert summary[slice_name]["fine_accuracy"] == expected_cell

    markdown = output.with_suffix(".md").read_text(encoding="utf-8")
    table = [
        [cell.strip().strip("`*") for cell in line.strip().strip("|").split("|")]
        for line in markdown.splitlines()
        if line.lstrip().startswith("|")
    ]
    _, _, *rows = table
    assert sorted(row[0] for row in rows) == sorted(SLICES)
    # Allow the formatter to choose how many trailing zeroes to display.
    cell_pattern = r"0\.50* \[0\.50*, 0\.50*\] n=1"
    for row in rows:
        if row[0] in ("A", "colloquial", "all"):
            assert any(re.fullmatch(cell_pattern, cell) for cell in row[1:])

    assert {path: path.read_bytes() for path in original_files} == original_files


@pytest.mark.parametrize(
    "field,value",
    [("dataset_sha256", "b" * 64), ("split", "test"), ("current", "2026-12-01")],
)
def test_compare_rejects_incompatible_runs(
    run_dirs: tuple[Path, Path],
    field: str,
    value: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # SPEC §11.4; task card criterion 6 and compare CLI compatibility contract.
    run_dir, base_dir = run_dirs
    record_path = base_dir / "run.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record[field] = value
    record_path.write_text(json.dumps(record), encoding="utf-8")

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 1
    assert capsys.readouterr().err.strip()
    assert not list(run_dir.glob("paired-vs-*"))


@pytest.mark.parametrize("name", ["run.json", "results.jsonl"])
def test_compare_rejects_missing_input_file(
    run_dirs: tuple[Path, Path], name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # SPEC §11.4; task card criterion 6 and compare CLI missing file contract.
    run_dir, base_dir = run_dirs
    (base_dir / name).unlink()

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 1
    assert capsys.readouterr().err.strip()
    assert not list(run_dir.glob("paired-vs-*"))


def test_compare_names_reports_after_base_directory(
    run_dirs: tuple[Path, Path], tmp_path: Path
) -> None:
    # M4 step 2 review task card, criterion 2 (SPEC §11.4).
    run_dir, base_dir = run_dirs
    record_path = base_dir / "run.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["run_id"] = "../../evil"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    original_paths = set(tmp_path.rglob("*"))

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 0

    reports = {run_dir / f"paired-vs-{base_dir.name}.{ext}" for ext in ("json", "md")}
    assert all(path.is_file() for path in reports)
    assert set(tmp_path.rglob("*")) == original_paths | reports


@pytest.mark.parametrize("field", ["dataset_sha256", "split", "current"])
@pytest.mark.parametrize("missing", [True, False], ids=["missing", "null"])
@pytest.mark.parametrize("invalid_side", ["run", "base", "both"])
def test_compare_rejects_missing_or_null_run_metadata(
    run_dirs: tuple[Path, Path], field: str, missing: bool, invalid_side: str
) -> None:
    # M4 step 2 review task card, criterion 3 (SPEC §11.4).
    run_dir, base_dir = run_dirs
    invalid_folders = {"run": (run_dir,), "base": (base_dir,), "both": run_dirs}
    for folder in invalid_folders[invalid_side]:
        record_path = folder / "run.json"
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if missing:
            del record[field]
        else:
            record[field] = None
        record_path.write_text(json.dumps(record), encoding="utf-8")

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 1


@pytest.mark.parametrize("duplicate_side", [0, 1], ids=["run", "base"])
def test_compare_rejects_duplicate_result_ids(
    run_dirs: tuple[Path, Path], duplicate_side: int
) -> None:
    # M4 step 2 review task card, criterion 4 (SPEC §11.4).
    run_dir, base_dir = run_dirs
    results_path = run_dirs[duplicate_side] / "results.jsonl"
    row = results_path.read_text(encoding="utf-8")
    results_path.write_text(row + row, encoding="utf-8")

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 1


@pytest.mark.parametrize("separator", ["\u2028", "\u2029"], ids=["u2028", "u2029"])
def test_compare_loads_raw_unicode_separators_in_jsonl_answers(
    run_dirs: tuple[Path, Path], separator: str
) -> None:
    # M4 step 2 review task card, criterion 5 (SPEC §11.4).
    run_dir, base_dir = run_dirs
    results_path = run_dir / "results.jsonl"
    row = json.loads(results_path.read_text(encoding="utf-8"))
    row["answer"] = f"Điều 7 Nghị định 168.{separator}Luật 36/2024/QH15 quy định khác."
    results_path.write_text(
        json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    compare = import_module("eval.compare")
    assert compare.main([str(run_dir), str(base_dir)]) == 0
    (report_path,) = run_dir.glob("paired-vs-*.json")
    summary = json.loads(report_path.read_text(encoding="utf-8"))
    assert summary["all"]["fine_accuracy"]["n"] == 1
