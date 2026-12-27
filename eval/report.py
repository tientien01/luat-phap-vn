"""Summaries with bootstrap CIs and the report files of one run (plan M3, step 8)."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

from eval.metrics.answer import is_refusal, refusal_pr
from eval.metrics.ci import bootstrap_ci, paired_bootstrap_diff
from eval.schema import GROUPS

if TYPE_CHECKING:
    from eval.run_eval import Result

METRICS = (
    "fine_accuracy",
    "total_fine_accuracy",
    "citation_precision",
    "citation_recall",
    "refusal_correct",
    "recall@5",
    "recall@10",
    "mrr",
    "temporal_precision",
)
SLICES = (*GROUPS, "colloquial", "all")
# point may be None for refusal_precision/recall (undefined): JSON null
Summary = dict[str, dict[str, dict[str, float | int | None]]]


def summarize(results: Sequence["Result"], seed: int = 0) -> Summary:
    out: Summary = {}
    for name in SLICES:
        rows = [
            r
            for r in results
            if name == "all"
            or r.sample.category == name
            or (name == "colloquial" and r.sample.style == "colloquial")
        ]
        out[name] = {}
        for metric in METRICS:
            values = [v for r in rows if (v := r.scores.get(metric)) is not None]
            if values:
                point, low, high = bootstrap_ci(values, seed=seed)
                out[name][metric] = {
                    "n": len(values),
                    "point": point,
                    "low": low,
                    "high": high,
                }
    pairs = [(is_refusal(r.answer), r.sample.category == "E") for r in results]
    for name, i in (("refusal_precision", 0), ("refusal_recall", 1)):

        def stat(ps: Sequence[tuple[bool, bool]], i: int = i) -> float:
            v = refusal_pr(ps)[i]
            return float("nan") if v is None else v

        cell: dict[str, float | int | None] = {"n": len(pairs), "point": None}
        if refusal_pr(pairs)[i] is not None:
            point, low, high = bootstrap_ci(pairs, stat, seed=seed)
            cell |= {"point": point, "low": low, "high": high}
        out["all"][name] = cell
    out["all"]["empty_answers"] = {"n": sum(r.empty for r in results)}
    return out


def _in_slice(row: Mapping[str, Any], name: str) -> bool:
    return (
        name == "all"
        or row["category"] == name
        or (name == "colloquial" and row["style"] == "colloquial")
    )


def paired_summary(
    rows: Sequence[Mapping[str, Any]],
    base_rows: Sequence[Mapping[str, Any]],
    seed: int = 0,
) -> Summary:
    """Run minus base per slice and metric, on `results.jsonl` rows paired by id."""
    base = {r["id"]: r for r in base_rows}
    pairs = [(r, base[r["id"]]) for r in rows if r["id"] in base]
    out: Summary = {}
    for name in SLICES:
        out[name] = {}
        for metric in METRICS:
            both = [
                (x, y)
                for r, b in pairs
                if _in_slice(r, name)
                and (x := r["scores"].get(metric)) is not None
                and (y := b["scores"].get(metric)) is not None
            ]
            if both:
                a, b2 = zip(*both, strict=True)
                point, low, high = paired_bootstrap_diff(a, b2, seed=seed)
                out[name][metric] = {
                    "n": len(both),
                    "point": point,
                    "low": low,
                    "high": high,
                }
    return out


def _cell(m: Mapping[str, float | int | None] | None) -> str:
    if m is None:
        return "-"
    if "point" not in m:
        return f"n={m['n']}"
    if m["point"] is None:
        return f"- n={m['n']}"
    if "low" not in m:
        return f"{m['point']:.2f} n={m['n']}"
    return f"{m['point']:.2f} [{m['low']:.2f}, {m['high']:.2f}] n={m['n']}"


def _dump(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1)


def write_report(
    out_dir: Path,
    record: Mapping[str, object],
    results: Sequence["Result"],
    summary: Mapping[str, Mapping[str, Mapping[str, float | int | None]]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    def write(name: str, text: str) -> None:
        (out_dir / name).write_text(text, encoding="utf-8", newline="\n")

    write(
        "results.jsonl",
        "".join(
            json.dumps(
                {
                    "id": r.sample.id,
                    "category": r.sample.category,
                    "style": r.sample.style,
                    "answer": r.answer,
                    "citations": list(r.citations),
                    "retrieved": [list(ids) for ids in r.retrieved],
                    "scores": r.scores,
                    "empty": r.empty,
                    # E6+ facts (intent, top score, retries, latency); rows of
                    # answers without any keep the M3 shape
                    **({"info": dict(r.info)} if r.info else {}),
                },
                ensure_ascii=False,
            )
            + "\n"
            for r in results
        ),
    )
    write("summary.json", _dump(summary) + "\n")
    columns = list(dict.fromkeys(m for metrics in summary.values() for m in metrics))
    lines = [
        f"# Eval report {record.get('run_id', '')}",
        "",
        *(f"- {k}: {v}" for k, v in record.items() if k != "run_id"),
        "",
        "Cells: point [95% bootstrap CI] n.",
        "",
        "| slice | " + " | ".join(columns) + " |",
        "|---" * (len(columns) + 1) + "|",
        *(
            f"| {name} | " + " | ".join(_cell(metrics.get(c)) for c in columns) + " |"
            for name, metrics in summary.items()
        ),
    ]
    write("report.md", "\n".join(lines) + "\n")
    # last: run_eval's test-rerun guard treats run.json as "this run finished"
    write("run.json", _dump(record) + "\n")
