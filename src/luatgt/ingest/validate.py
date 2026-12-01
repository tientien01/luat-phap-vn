"""Invariant checks, manual review queue and coverage report (SPEC §5.4).

`uv run python -m luatgt.ingest.validate` parses the corpus, consolidates it,
extracts references, writes every failure to `data/manual_review/<doc>.yaml`
and the coverage report to `data/reports/ingest_<date>.json`. Nothing is
dropped silently: each item names the failing check and the reason.
"""

import json
import random
import sys
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import Any

import yaml

from luatgt.ingest.consolidate import (
    Consolidation,
    Version,
    amended_document,
    doc_slug,
    run,
)
from luatgt.ingest.parse import Article, check_structure
from luatgt.ingest.references import Reference, document_references

REVIEW = Path("data/manual_review")
REPORTS = Path("data/reports")
SAMPLE_SEED = 20261201  # fixed so a re-run draws the same spot-check sample
_AMENDING_TITLE = ("Sửa đổi", "Bãi bỏ", "Bổ sung")


def temporal_problems(cons: Consolidation) -> list[str]:
    """§5.4 Temporal: valid_from < valid_to; at most one version per date;
    no gap between consecutive versions of a provision."""
    by_pid: dict[str, list[Version]] = {}
    for v in cons.versions:
        by_pid.setdefault(v.provision_id, []).append(v)
    out: list[str] = []
    for pid, vs in by_pid.items():
        vs.sort(key=lambda v: v.valid_from)
        out += [
            f"{pid}: empty interval {v.valid_from}..{v.valid_to}"
            for v in vs
            if v.valid_to is not None and v.valid_to <= v.valid_from
        ]
        for a, b in pairwise(vs):
            if a.valid_to is None or a.valid_to > b.valid_from:
                out.append(f"{pid}: versions overlap from {b.valid_from}")
            elif a.valid_to < b.valid_from:
                out.append(f"{pid}: gap {a.valid_to}..{b.valid_from}")
    return out


def reference_cycles(refs: list[Reference]) -> list[list[str]]:
    """§5.4 References: cycles among resolved references (each found once)."""
    graph: dict[str, list[str]] = {}
    for r in refs:
        if r.resolved:
            graph.setdefault(r.from_provision, []).append(r.to_provision)
    cycles: list[list[str]] = []
    state: dict[str, int] = {}  # 1 = on the current path, 2 = done
    for root in graph:
        if root in state:
            continue
        stack: list[tuple[str, int]] = [(root, 0)]
        path: list[str] = []
        while stack:
            node, i = stack.pop()
            if i == 0:
                state[node] = 1
                path.append(node)
            nxt = graph.get(node, [])
            if i < len(nxt):
                stack.append((node, i + 1))
                child = nxt[i]
                if state.get(child) == 1:
                    cycles.append(path[path.index(child) :] + [child])
                elif child not in state:
                    stack.append((child, 0))
            else:
                state[node] = 2
                path.pop()
    return cycles


def _sample(
    results: dict[str, Consolidation], refs: dict[str, list[Reference]]
) -> list[dict[str, Any]]:
    """50 records for the §5.4 spot check: 20 amended versions, 15 original
    versions, 15 resolved references, drawn with a fixed seed."""
    rng = random.Random(SAMPLE_SEED)
    amended = [v for c in results.values() for v in c.versions if v.amended_by]
    original = [v for c in results.values() for v in c.versions if not v.amended_by]
    resolved = [r for rs in refs.values() for r in rs if r.resolved]

    def text_of(pid: str) -> str:
        """Original text of a provision (an amending command or a referrer)."""
        cons = results.get(pid.split("#")[0])
        p = cons.provisions.get(pid) if cons else None
        return p.text if p else ""

    def version(v: Version) -> dict[str, Any]:
        return {
            "kind": "version",
            "provision_id": v.provision_id,
            "valid_from": str(v.valid_from),
            "valid_to": str(v.valid_to) if v.valid_to else None,
            "amended_by": v.amended_by,
            "content": v.content,
            # what to compare against: the amending command, or the source file
            "source": text_of(v.amended_by) if v.amended_by else "original text",
            "ok": None,
        }

    def reference(r: Reference) -> dict[str, Any]:
        return {
            "kind": "reference",
            "from": r.from_provision,
            "to": r.to_provision,
            "phrase": r.text,
            "source": text_of(r.from_provision),
            "ok": None,
        }

    picks = rng.sample(amended, min(20, len(amended)))
    picks += rng.sample(original, min(15, len(original)))
    out = [version(v) for v in picks]
    out += [reference(r) for r in rng.sample(resolved, min(15, len(resolved)))]
    return out


def validate(
    parsed: dict[str, list[Article]],
    expected_articles: dict[str, int | None],
    ends: dict[str, date | None],
    sources_only: frozenset[str] = frozenset(),
) -> tuple[dict[str, Any], dict[str, list[dict[str, str]]]]:
    """(coverage report, manual review items per document)."""
    results, unparsed = run(parsed, ends, sources_only)
    review: dict[str, list[dict[str, str]]] = {d: [] for d in parsed}
    for u in unparsed:
        review.setdefault(u.source.split("#")[0], []).append(
            {
                "check": "effective dates",
                "item": u.source,
                "reason": u.reason,
                "text": u.text,
            }
        )
    docs: dict[str, Any] = {}
    refs_by_doc: dict[str, list[Reference]] = {}
    for doc_id, arts in parsed.items():
        items = review[doc_id]
        structure = check_structure(arts, expected_articles.get(doc_id))
        items += [
            {"check": "structure", "item": doc_id, "reason": p, "text": ""}
            for p in structure
        ]
        entry: dict[str, Any] = {
            "articles": len(arts),
            "structure_problems": len(structure),
            "structure_ok_pct": round(
                100 * (1 - len(structure) / max(len(arts), 1)), 1
            ),
        }
        cons = results.get(doc_id)
        if cons is not None:
            skip = {
                str(a.number)
                for a in arts
                if amended_document(a) or a.title.startswith(_AMENDING_TITLE)
            }
            refs, ext = document_references(cons, skip)
            refs_by_doc[doc_id] = refs
            temporal = temporal_problems(cons)
            cycles = reference_cycles(refs)
            failed = {p.source for p in cons.problems}
            items += [
                {
                    "check": "consolidation",
                    "item": p.source,
                    "reason": p.reason,
                    "text": p.text,
                }
                for p in cons.problems
            ]
            items += [
                {"check": "temporal", "item": doc_id, "reason": t, "text": ""}
                for t in temporal
            ]
            items += [
                {
                    "check": "references",
                    "item": r.from_provision,
                    "reason": f"unresolved: {r.to_provision}",
                    "text": r.text,
                }
                for r in refs
                if not r.resolved
            ]
            items += [
                {
                    "check": "references",
                    "item": e.from_provision,
                    "reason": "other document (v1: manual)",
                    "text": e.text,
                }
                for e in ext
            ]
            items += [
                {
                    "check": "references",
                    "item": c[0],
                    "reason": "cycle: " + " -> ".join(c),
                    "text": "",
                }
                for c in cycles
            ]
            ok_refs = sum(r.resolved for r in refs)
            entry |= {
                "provisions": len(cons.provisions),
                "versions": len(cons.versions),
                "versions_from_amendments": sum(
                    v.amended_by is not None for v in cons.versions
                ),
                "temporal_problems": len(temporal),
                "references": len(refs),
                "references_resolved_pct": round(100 * ok_refs / len(refs), 1)
                if refs
                else None,
                "references_other_documents": len(ext),
                "reference_cycles": len(cycles),
                "amendment_commands": cons.commands,
                "amendments_applied_pct": (
                    round(100 * (1 - len(failed) / cons.commands), 1)
                    if cons.commands
                    else None
                ),
            }
        entry["violations_extracted_pct"] = None  # M5 (extract.py)
        entry["manual_review_items"] = len(items)
        docs[doc_id] = entry
    report = {
        "date": str(date.today()),
        "documents": docs,
        "spot_check": {
            "seed": SAMPLE_SEED,
            "records": _sample(results, refs_by_doc),
            "precision": None,  # filled in after the check (§5.4)
        },
    }
    return report, review


def main() -> int:
    from luatgt.ingest.fetch import load_manifest, utf8_stdio
    from luatgt.ingest.parse import parse
    from luatgt.ingest.text import document_lines

    utf8_stdio()
    manifest = load_manifest()
    parsed = {d.id: parse(document_lines(d)) for d in manifest}
    report, review = validate(
        parsed,
        {d.id: d.articles for d in manifest},
        {d.id: d.effective_to for d in manifest},
        frozenset(d.id for d in manifest if d.role == "amendments-only"),
    )
    REVIEW.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    for doc_id, items in review.items():
        path = REVIEW / (doc_slug(doc_id) + ".yaml")
        if items:
            path.write_text(
                yaml.safe_dump(items, allow_unicode=True, sort_keys=False, width=100),
                encoding="utf-8",
            )
        elif path.exists():
            path.unlink()
    out = REPORTS / f"ingest_{report['date']}.json"
    out.write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    # the same 50 records as an editable checklist: set `ok: true/false`
    sheet = REPORTS / f"spot_check_{report['date']}.yaml"
    if not sheet.exists():  # never overwrite answers already given
        sheet.write_text(
            yaml.safe_dump(
                report["spot_check"]["records"],
                allow_unicode=True,
                sort_keys=False,
                width=100,
            ),
            encoding="utf-8",
        )
    for doc_id, e in report["documents"].items():
        print(
            f"{doc_id}: structure {e['structure_ok_pct']}%, refs "
            f"{e.get('references_resolved_pct')}%, amendments "
            f"{e.get('amendments_applied_pct')}%, review {e['manual_review_items']}"
        )
    print(f"report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
