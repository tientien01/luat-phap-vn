"""Reference expansion: add the provisions that point back at a retrieved
one, such as additional penalties and point deductions (SPEC §7.2 step 3,
plan M4 step 6)."""

import json
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from pathlib import Path

from luatgt.ingest.index import Chunk
from luatgt.ingest.references import extract
from luatgt.retrieval.temporal import Period, overlaps

Graph = Mapping[str, Sequence[tuple[str, date, date | None]]]

# a clause introducing penalties that refer back to a behavior, not "trừ
# các hành vi ..." exclusions
MARKERS = (
    "hình thức xử phạt bổ sung",
    "trừ điểm giấy phép",
    "biện pháp khắc phục hậu quả",
)


def _marked(text: str) -> bool:
    low = text.lower()
    return any(m in low for m in MARKERS)


def load_graph(
    folder: Path = Path("data/processed/consolidated"),
) -> dict[str, list[tuple[str, date, date | None]]]:
    """Target provision id -> (referencing provision id, version interval)."""
    graph: dict[str, list[tuple[str, date, date | None]]] = {}
    for path in sorted(folder.glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        doc = d["document_id"]
        if "/QH" in doc:  # laws list measures in general; penalties live in decrees
            continue
        provisions = {p["id"]: p for p in d["provisions"]}
        contents: dict[str, list[str]] = {}
        for v in d["versions"]:
            contents.setdefault(v["provision_id"], []).append(v["content"])
        for v in d["versions"]:
            p = provisions.get(v["provision_id"])
            if p is None:
                continue
            parent = contents.get(p["parent_id"] or "", [])
            if not (_marked(v["content"]) or any(_marked(t) for t in parent)):
                continue
            refs, _ = extract(doc, p["id"], p["article"], v["content"], p["clause"])
            start = date.fromisoformat(v["valid_from"])
            end = date.fromisoformat(v["valid_to"]) if v["valid_to"] else None
            for r in refs:
                edge = (p["id"], start, end)
                if r.to_provision in provisions and edge not in graph.get(
                    r.to_provision, []
                ):
                    graph.setdefault(r.to_provision, []).append(edge)
    return graph


def expand(
    hits: Sequence[Chunk],
    chunks: Sequence[Chunk],
    graph: Graph,
    period: Period,
    limit: int = 5,
) -> list[Chunk]:
    holding: dict[str, list[Chunk]] = {}
    for c in chunks:
        for pid in c.provision_ids:
            holding.setdefault(pid, []).append(c)
    seen = {c.id for c in hits}
    per_hit: list[list[Chunk]] = []
    for hit in hits:
        found: list[Chunk] = []
        # pairwise overlaps of intervals on a line give one common day (Helly)
        hit_last = hit.valid_to - timedelta(days=1) if hit.valid_to else date.max
        for pid in hit.provision_ids:
            for target in _with_ancestors(pid):  # "khoản 1" covers its points
                for src, start, end in graph.get(target, ()):
                    if not (
                        overlaps(start, end, period)
                        and overlaps(start, end, (hit.valid_from, hit_last))
                    ):
                        continue
                    last = end - timedelta(days=1) if end else date.max  # inclusive
                    for c in holding.get(src, []):
                        if (
                            c.id not in seen
                            and overlaps(c.valid_from, c.valid_to, period)
                            and overlaps(c.valid_from, c.valid_to, (start, last))
                            and overlaps(
                                c.valid_from, c.valid_to, (hit.valid_from, hit_last)
                            )
                        ):
                            seen.add(c.id)
                            found.append(c)
        per_hit.append(found)
    out: list[Chunk] = []
    for rank in range(max(map(len, per_hit), default=0)):  # round robin by hit
        out += [found[rank] for found in per_hit if rank < len(found)]
    return out[:limit]


def _with_ancestors(pid: str) -> list[str]:
    """ "doc#D6.K1.a" -> itself, "doc#D6.K1", "doc#D6"."""
    doc, _, path = pid.partition("#")
    parts = path.split(".")
    return [f"{doc}#{'.'.join(parts[:n])}" for n in range(len(parts), 0, -1)]
