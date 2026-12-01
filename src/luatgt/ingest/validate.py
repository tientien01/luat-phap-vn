"""Invariant checks, manual review queue and coverage report (SPEC §5.4).

`uv run python -m luatgt.ingest.validate` parses the corpus, consolidates it,
extracts references, writes every failure to `data/manual_review/<doc>.yaml`
and the coverage report to `data/reports/ingest_<date>.json`. Nothing is
dropped silently: each item names the failing check and the reason.
"""

import json
import random
import re
import sys
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from itertools import pairwise
from pathlib import Path
from typing import Any

import yaml

from luatgt.ingest.consolidate import (
    Consolidation,
    Version,
    amended_document,
    as_of,
    block_units,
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
        # an Article passes when no clause/point message names it; document-
        # wide gaps (count mismatch, numbering) show up in coverage instead
        bad = {m[1] for p in structure if (m := re.match(r"Article (\S+?)[: ]", p))}
        expected = expected_articles.get(doc_id)
        entry: dict[str, Any] = {
            "articles": len(arts),
            "articles_expected": expected,
            "article_coverage_pct": round(100 * min(len(arts), expected) / expected, 1)
            if expected
            else None,
            "structure_problems": len(structure),
            "structure_ok_pct": round(
                100 * (1 - len(bad) / len(arts)) if arts else 0.0, 1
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


# --- cross-check against a consolidated text (VBHN), SPEC §3.1/§3.2 ---

_FOOTNOTE_MARK = re.compile(r"\[\d+\]")
# "Chương II", "Mục 2", and one-line "Mục 2. VI PHẠM QUY ĐỊNH ..." headings
_HEADING = re.compile(r"^(Chương [IVXLC]+|Mục \d+)(\.\s.*)?$")
_REPEALED = re.compile(r"\(?(được )?bãi bỏ\)?\.?$", re.IGNORECASE)


def _norm(text: str) -> str:
    # "Ð" (U+00D0, Icelandic Eth) appears for "Đ" in the 100/2019 source text
    text = unicodedata.normalize("NFC", _FOOTNOTE_MARK.sub("", text)).replace("Ð", "Đ")
    return re.sub(r"\s+", " ", text).strip().strip(";.,:”“\"' ")


def vbhn_units(lines: list[str]) -> dict[str, str]:
    """Provision suffix ("D6.K5.a") -> normalized text of a VBHN. Chapter and
    section headings, footnotes and "(được bãi bỏ)" units are left out."""
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Điều 1."))
    body: list[str] = []
    for ln in lines[start:]:
        if re.match(r"^\[\d+\]", ln):  # footnotes start after the last Article
            break
        if _HEADING.match(ln) or (ln.isupper() and len(ln) > 3):
            continue
        body.append(_FOOTNOTE_MARK.sub("", ln))
    out: dict[str, str] = {}
    for u in block_units("VBHN", "\n".join(body), "0"):
        text = _norm(f"{u.heading} | {u.text}" if u.clause is None else u.text)
        # "h) (được bãi bỏ)" or "Điều 83. ... (được bãi bỏ)"
        own = u.text if u.clause is not None or u.text else u.heading
        if not (_REPEALED.fullmatch(_norm(u.text)) or _REPEALED.search(_norm(own))):
            out[u.id.split("#", 1)[1]] = text
    return out


def cross_check(
    cons: Consolidation, vbhn: dict[str, str], when: date
) -> dict[str, Any]:
    """Compare the consolidated text on `when` with a VBHN, provision by
    provision. Returns counts and per-id status, never the VBHN text."""
    ours: dict[str, str] = {}
    for pid, p in cons.provisions.items():
        v = as_of(cons, pid, when)
        if v is not None:
            key = pid.split("#", 1)[1]
            ours[key] = _norm(
                f"{v.heading} | {v.content}" if p.clause is None else v.content
            )
    items: dict[str, dict[str, Any]] = {}
    for key in sorted(set(ours) | set(vbhn)):
        if key not in vbhn:
            items[key] = {"status": "only_ours"}
        elif key not in ours:
            items[key] = {"status": "only_vbhn"}
        elif ours[key] == vbhn[key]:
            items[key] = {"status": "match"}
        else:
            ratio = SequenceMatcher(None, ours[key], vbhn[key]).ratio()
            items[key] = {
                "status": "near" if ratio >= 0.97 else "differs",
                "similarity": round(ratio, 3),
            }
    counts: dict[str, int] = {}
    for it in items.values():
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    return {"as_of": str(when), "counts": counts, "items": items}


def _vbhn_main(path: Path, doc_id: str, when: date) -> int:
    from luatgt.ingest.fetch import load_manifest
    from luatgt.ingest.parse import parse
    from luatgt.ingest.text import EXPORTED, document_lines, file_lines

    manifest = load_manifest()
    parsed = {d.id: parse(document_lines(d)) for d in manifest}
    results, _ = run(
        parsed,
        {d.id: d.effective_to for d in manifest},
        frozenset(d.id for d in manifest if d.role == "amendments-only"),
    )
    check = cross_check(results[doc_id], vbhn_units(file_lines(path, EXPORTED)), when)
    check |= {"document_id": doc_id, "vbhn_file": path.name}
    out = REPORTS / f"vbhn_check_{doc_slug(doc_id)}_{date.today()}.json"
    out.write_text(
        json.dumps(check, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    # pre-check the spot-check sheet: versions valid on `when` get a status
    sheet = REPORTS / f"spot_check_{date.today()}.yaml"
    if sheet.exists():
        records = yaml.safe_load(sheet.read_text(encoding="utf-8"))
        for r in records:
            covers = (
                r["kind"] == "version"
                and r["provision_id"].startswith(doc_id + "#")
                and r["valid_from"] <= str(when)
                and (r["valid_to"] is None or str(when) < r["valid_to"])
            )
            key = r["provision_id"].split("#", 1)[1] if covers else None
            r["precheck"] = check["items"].get(key, {}).get("status") if key else "n/a"
        # a person reviews every record the VBHN could not confirm, plus 10
        # confirmed ones drawn at random (the plan's spot-check decision)
        matched = [i for i, r in enumerate(records) if r["precheck"] == "match"]
        audit = set(random.Random(SAMPLE_SEED).sample(matched, min(10, len(matched))))
        for i, r in enumerate(records):
            r["review"] = r["precheck"] != "match" or i in audit
        sheet.write_text(
            yaml.safe_dump(records, allow_unicode=True, sort_keys=False, width=100),
            encoding="utf-8",
        )
    print(f"{doc_id} vs {path.name} on {when}: {check['counts']}")
    print(f"report: {out}")
    return 0


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return (round(centre - half, 3), round(centre + half, 3))


def spot_check_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    """§5.4 precision from the filled sheet, over the records a person graded.
    Every record needs a grade unless the VBHN pre-check matched it and it was
    not drawn for audit; such a match confirms the text on one day only, not
    the validity dates, so it is counted apart and never as correct."""
    auto = [r for r in records if not r.get("review") and r.get("precheck") == "match"]
    human = [r for r in records if not any(r is a for a in auto)]
    if missing := sum(r.get("ok") is None for r in human):
        raise ValueError(f"spot check: {missing} records still need ok: true/false")
    good_h = sum(r["ok"] is True for r in human)
    n, k = len(human), good_h
    by_kind: dict[str, dict[str, int]] = {}
    for r in human:
        kind = (
            "reference"
            if r["kind"] == "reference"
            else "amended version"
            if r.get("amended_by")
            else "original version"
        )
        row = by_kind.setdefault(kind, {"ok": 0, "wrong": 0})
        row["ok" if r["ok"] else "wrong"] += 1
    return {
        "precision": round(k / n, 4) if n else None,
        "ci95": wilson(k, n),
        "correct": k,
        "checked": n,
        "vbhn_text_match_only": len(auto),
        "by_kind": by_kind,
        "wrong": [
            {"id": r.get("provision_id") or r.get("from"), "note": r.get("note", "")}
            for r in human
            if r["ok"] is False
        ],
    }


_GRADES = ("ok", "note", "precheck", "review")


def _record_key(r: dict[str, Any]) -> str:
    """What a grade was given for: the record minus its grade fields."""
    return json.dumps({k: v for k, v in r.items() if k not in _GRADES}, sort_keys=True)


def carry_grades(
    records: list[dict[str, Any]], old: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """`records` with the grades of identical records in `old`; a changed or
    new record starts ungraded."""
    graded = {_record_key(r): r for r in old}
    return [
        r | {g: graded[key][g] for g in _GRADES if g in graded[key]}
        if (key := _record_key(r)) in graded
        else dict(r)
        for r in records
    ]


def _spot_check_main(day: str) -> int:
    sheet = REPORTS / f"spot_check_{day}.yaml"
    report_path = REPORTS / f"ingest_{day}.json"
    records = yaml.safe_load(sheet.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if [_record_key(r) for r in records] != [
        _record_key(r) for r in report["spot_check"]["records"]
    ]:
        raise ValueError(f"{sheet} does not grade the sample in {report_path}")
    summary = spot_check_summary(records)
    report["spot_check"] |= summary
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    from luatgt.ingest.fetch import load_manifest, utf8_stdio
    from luatgt.ingest.parse import parse
    from luatgt.ingest.text import document_lines

    utf8_stdio()
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--spot-check"]:
        # --spot-check [YYYY-MM-DD]: record precision from the filled sheet
        return _spot_check_main(args[1] if len(args) > 1 else str(date.today()))
    if args[:1] == ["--vbhn"]:
        # --vbhn PATH [DOC_ID] [YYYY-MM-DD]: local cross-check (SPEC §3.2)
        doc_id = args[2] if len(args) > 2 else "100/2019/NĐ-CP"
        when = date.fromisoformat(args[3]) if len(args) > 3 else date(2023, 6, 1)
        return _vbhn_main(Path(args[1]), doc_id, when)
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
    # a re-run keeps the answers given for records that did not change
    sheet = REPORTS / f"spot_check_{report['date']}.yaml"
    old = yaml.safe_load(sheet.read_text(encoding="utf-8")) if sheet.exists() else []
    sheet.write_text(
        yaml.safe_dump(
            carry_grades(report["spot_check"]["records"], old),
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
