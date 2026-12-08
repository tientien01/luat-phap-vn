"""M7 step 7: README result tables from run dirs (plan m7-benchmark-release step 7;
evaluation.md 11.4). Contract: eval/readme_tables.py main(argv) -> int."""

import json
from pathlib import Path

from eval.readme_tables import main

T1 = (
    "| Config | Fine accuracy | Citation P | Citation R | Recall@10 "
    "| Temporal precision | Refusal P / R |\n|---|---|---|---|---|---|---|"
)
T2 = (
    "| Config | A current | B point-in-time | C cross-period | Colloquial |\n"
    "|---|---|---|---|---|"
)
T3 = (
    "| Run | Fine acc. | Citation P | MRR | Temporal precision |\n|---|---|---|---|---|"
)


def cell(point, low, high, n=10):
    return {"n": n, "point": point, "low": low, "high": high}


def summary(**over):
    s = {
        k: {
            "fine_accuracy": cell(0.25, 0.10, 0.45, 20),
            "citation_precision": cell(0.5, 0.4, 0.6),
            "citation_recall": cell(0.3, 0.2, 0.4),
            "recall@10": cell(0.8, 0.7, 0.9),
            "temporal_precision": cell(0.6, 0.5, 0.7),
            "refusal_precision": cell(1.0, 0.9, 1.0),
            "refusal_recall": cell(0.5, 0.25, 0.75),
        }
        for k in ["A", "B", "C", "D", "E", "colloquial", "all"]
    }
    s.update(over)
    return s


def make(root: Path, name, config, summ=None, split="dev", sha="abc", paired=None):
    d = root / name
    d.mkdir()
    (d / "run.json").write_text(
        json.dumps(
            {
                "run_id": name,
                "config": config,
                "split": split,
                "dataset_sha256": sha,
            }
        )
    )
    (d / "summary.json").write_text(json.dumps(summ or summary()))
    for base, content in (paired or {}).items():
        (d / f"paired-vs-{base}.json").write_text(json.dumps(content))
    return str(d)


def paired(fine=(0.09, 0.02, 0.17)):
    return {
        "all": {
            "fine_accuracy": cell(*fine),
            "citation_precision": cell(0.48, 0.3, 0.6),
            "mrr": cell(-0.02, -0.1, 0.05),
            "temporal_precision": cell(-0.004, -0.2, 0.0),
        }
    }


def run(capsys, *argv):
    rc = main(list(argv))
    out = capsys.readouterr()
    return rc, out.out, out.err


def test_table1_row(tmp_path, capsys):
    d = make(tmp_path, "r1", "E1")
    rc, out, _ = run(capsys, d)
    assert rc == 0
    assert T1 in out
    assert (
        "| E1 | 0.25 [0.10, 0.45] | 0.50 [0.40, 0.60] | 0.30 [0.20, 0.40] "
        "| 0.80 [0.70, 0.90] | 0.60 [0.50, 0.70] "
        "| 1.00 [0.90, 1.00] / 0.50 [0.25, 0.75] |"
    ) in out.splitlines()


def test_table2_row_with_n(tmp_path, capsys):
    d = make(tmp_path, "r1", "E1")
    _, out, _ = run(capsys, d)
    assert T2 in out
    assert (
        "| E1 | 0.25 [0.10, 0.45] n=20 | 0.25 [0.10, 0.45] n=20 "
        "| 0.25 [0.10, 0.45] n=20 | 0.25 [0.10, 0.45] n=20 |"
    ) in out.splitlines()


def test_missing_or_null_metric_prints_en_dash(tmp_path, capsys):
    s = summary()
    del s["all"]["recall@10"]
    s["all"]["refusal_precision"] = cell(None, None, None, 0)
    s["B"]["fine_accuracy"] = cell(None, None, None, 0)
    d = make(tmp_path, "r1", "E1", s)
    _, out, _ = run(capsys, d)
    lines = out.splitlines()
    assert (
        "| E1 | 0.25 [0.10, 0.45] | 0.50 [0.40, 0.60] | 0.30 [0.20, 0.40] "
        "| – | 0.60 [0.50, 0.70] | – / 0.50 [0.25, 0.75] |"
    ) in lines
    assert (
        "| E1 | 0.25 [0.10, 0.45] n=20 | – | 0.25 [0.10, 0.45] n=20 "
        "| 0.25 [0.10, 0.45] n=20 |"
    ) in lines


def test_rows_follow_argument_order(tmp_path, capsys):
    a = make(tmp_path, "ra", "EA")
    b = make(tmp_path, "rb", "EB")
    _, out, _ = run(capsys, b, a)
    rows = [ln for ln in out.splitlines() if ln.startswith(("| EA", "| EB"))]
    assert [r[:5] for r in rows] == ["| EB ", "| EA ", "| EB ", "| EA "]


def test_table3_signed_cells(tmp_path, capsys):
    base = make(tmp_path, "base", "E9")
    new = make(tmp_path, "new", "E10", paired={"base": paired()})
    rc, out, _ = run(capsys, base, new)
    assert rc == 0
    assert T3 in out
    assert (
        "| E10 vs E9 | +0.09 [+0.02, +0.17] | +0.48 [+0.30, +0.60] "
        "| −0.02 [−0.10, +0.05] | −0.00 [−0.20, +0.00] |"
    ) in out.splitlines()


def test_table3_ignores_unmatched_paired_files(tmp_path, capsys):
    base = make(tmp_path, "base", "E9")
    new = make(
        tmp_path, "new", "E10", paired={"base": paired(), "not-a-given-run": paired()}
    )
    _, out, _ = run(capsys, base, new)
    assert out.count(" vs ") == 1


def test_table3_order_run_then_base(tmp_path, capsys):
    p = paired()
    a = make(tmp_path, "a", "EA")
    b = make(tmp_path, "b", "EB", paired={"a": p})
    c = make(tmp_path, "c", "EC", paired={"b": p, "a": p})
    _, out, _ = run(capsys, a, b, c)
    rows = [ln.split(" | ")[0] for ln in out.splitlines() if " vs " in ln]
    assert rows == ["| EB vs EA", "| EC vs EA", "| EC vs EB"]


def test_table3_omitted_without_match(tmp_path, capsys):
    d = make(tmp_path, "r1", "E1", paired={"other": paired()})
    _, out, _ = run(capsys, d)
    assert "| Run |" not in out
    assert " vs " not in out


def test_tables_separated_by_one_blank_line(tmp_path, capsys):
    base = make(tmp_path, "base", "E9")
    new = make(tmp_path, "new", "E10", paired={"base": paired()})
    _, out, _ = run(capsys, base, new)
    blocks = out.strip("\n").split("\n\n")
    assert [b.splitlines()[0] for b in blocks] == [
        T1.splitlines()[0],
        T2.splitlines()[0],
        T3.splitlines()[0],
    ]


def test_refuses_mixed_split(tmp_path, capsys):
    a = make(tmp_path, "a", "EA", split="dev")
    b = make(tmp_path, "b", "EB", split="test")
    rc, out, err = run(capsys, a, b)
    assert (rc, out) == (1, "")
    assert "split" in err


def test_refuses_mixed_dataset_sha(tmp_path, capsys):
    a = make(tmp_path, "a", "EA", sha="x")
    b = make(tmp_path, "b", "EB", sha="y")
    rc, out, err = run(capsys, a, b)
    assert (rc, out) == (1, "")
    assert "dataset_sha256" in err


def test_refuses_missing_files_and_bad_json(tmp_path, capsys):
    ok = make(tmp_path, "ok", "E1")
    no_run = Path(make(tmp_path, "n1", "E2"))
    (no_run / "run.json").unlink()
    no_sum = Path(make(tmp_path, "n2", "E3"))
    (no_sum / "summary.json").unlink()
    bad = Path(make(tmp_path, "n3", "E4"))
    (bad / "summary.json").write_text("{not json")
    for broken in (no_run, no_sum, bad):
        rc, out, err = run(capsys, ok, str(broken))
        assert (rc, out) == (1, "")
        assert err.strip()
