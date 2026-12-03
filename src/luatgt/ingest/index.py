"""Point-level chunks with a context header, one per provision version
(SPEC §5.2, plan M4 step 3). The index holds every version; E3 filters by
date at query time."""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from luatgt.ingest.consolidate import Provision, Version, provision_id


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    document_id: str
    provision_ids: tuple[str, ...]
    valid_from: date
    valid_to: date | None  # exclusive; None = still valid


def doc_label(document_id: str) -> str:
    if "/QH" in document_id:
        return f"Luật {document_id}"
    if "/NĐ-CP" in document_id:
        return f"Nghị định {document_id}"
    return document_id


def _at(versions: Sequence[Version], day: date) -> Version | None:
    for v in versions:
        if v.valid_from <= day and (v.valid_to is None or day < v.valid_to):
            return v
    return None


def _validity(start: date, end: date | None) -> str:
    if end is None:
        return f"Hiệu lực: từ {start:%d/%m/%Y} đến nay"
    last = end - timedelta(days=1)
    return f"Hiệu lực: từ {start:%d/%m/%Y} đến hết {last:%d/%m/%Y}"


class _Doc:
    def __init__(
        self,
        document_id: str,
        provisions: Sequence[Provision],
        versions: Sequence[Version],
    ) -> None:
        self.id = document_id
        self.provisions = provisions
        self.by_id = {p.id: p for p in provisions}
        self.vers: dict[str, list[Version]] = {}
        for v in versions:
            self.vers.setdefault(v.provision_id, []).append(v)
        self.children: dict[str | None, list[Provision]] = {}
        for p in provisions:
            self.children.setdefault(p.parent_id, []).append(p)

    def at(self, pid: str | None, day: date) -> Version | None:
        return None if pid is None else _at(self.vers.get(pid, []), day)

    def descendants(self, pid: str) -> list[Provision]:
        out: list[Provision] = []
        for c in self.children.get(pid, []):  # input is in reading order
            out += [c, *self.descendants(c.id)]
        return out

    def ancestors(self, p: Provision) -> list[Provision]:
        out: list[Provision] = []
        while p.parent_id is not None and p.parent_id in self.by_id:
            p = self.by_id[p.parent_id]
            out.append(p)
        return out

    def body(
        self, unit: Provision, members: Sequence[Provision], day: date
    ) -> tuple[str, tuple[str, ...]] | None:
        """Header, context and body lines at `day`, with the provision ids
        whose text they hold; None when the unit has no version then."""
        own = self.at(unit.id, day)
        if own is None or not (own.content.strip() or members):
            return None  # no text of its own then (e.g. a repealed intro)
        art = self.by_id.get(provision_id(self.id, unit.article), unit)
        art_v = self.at(art.id, day)
        heading = art_v.heading if art_v else art.heading
        path = [doc_label(self.id), f"Điều {unit.article}. {heading}".rstrip(". ")]
        if unit.clause is not None:
            path.append(f"Khoản {unit.clause}")
        if unit.point is not None:
            path.append(f"Điểm {unit.point}")
        lines = [f"[{' > '.join(path)}]"]
        if unit.point is not None:
            clause_v = self.at(unit.parent_id, day)
            lines.append(clause_v.content if clause_v else "")
        lines.append(own.content)
        ids = [unit.id]
        for m in members:
            mv = self.at(m.id, day)
            if mv is not None:
                ids.append(m.id)
                label = f"{m.point})" if m.point is not None else f"{m.clause}."
                lines.append(f"{label} {mv.content}")
        return "\n".join(x for x in lines if x.strip()), tuple(ids)

    def chunks(self, unit: Provision, members: Sequence[Provision]) -> list[Chunk]:
        """One chunk per interval on which the unit, its ancestors and its
        members keep one version each; adjacent equal texts merge."""
        bounds: set[date] = set()
        for p in [unit, *self.ancestors(unit), *members]:
            for v in self.vers.get(p.id, []):
                bounds.add(v.valid_from)
                if v.valid_to is not None:
                    bounds.add(v.valid_to)
        days = sorted(bounds)
        spans: list[tuple[date, date | None, str, tuple[str, ...]]] = []
        for i, start in enumerate(days):
            end = days[i + 1] if i + 1 < len(days) else None
            got = self.body(unit, members, start)
            if got is None:
                continue
            if spans and spans[-1][1] == start and spans[-1][2:] == got:
                spans[-1] = (spans[-1][0], end, *got)
            else:
                spans.append((start, end, *got))
        return [
            Chunk(
                f"{unit.id}@{start.isoformat()}",
                f"{text}\n{_validity(start, end)}",
                self.id,
                ids,
                start,
                end,
            )
            for start, end, text, ids in spans
        ]


def chunk_document(
    document_id: str,
    provisions: Sequence[Provision],
    versions: Sequence[Version],
    count_tokens: Callable[[str], int],
    limit: int = 800,
) -> list[Chunk]:
    doc = _Doc(document_id, provisions, versions)
    out: list[Chunk] = []
    if "/QH" not in document_id:  # decree: every leaf provision
        for p in provisions:
            if not doc.children.get(p.id):
                out += doc.chunks(p, [])
        return out
    for art in doc.children.get(None, []):  # law: Article, split by Clause if long
        whole = doc.chunks(art, doc.descendants(art.id))
        if all(count_tokens(c.text) <= limit for c in whole):
            out += whole
            continue
        if any(v.content.strip() for v in doc.vers.get(art.id, [])):
            out += doc.chunks(art, [])
        for clause in doc.children.get(art.id, []):
            out += doc.chunks(clause, doc.descendants(clause.id))
    return out


def load_chunks(
    count_tokens: Callable[[str], int],
    folder: Path = Path("data/processed/consolidated"),
) -> list[Chunk]:
    docs = [
        json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))
    ]
    # Articles whose commands were consolidated into the amended document: their
    # text lives on there with its own dates (a staged rule included), so
    # indexing the command too would let it bypass the period filter
    commands = {
        v["amended_by"].split(".", 1)[0]  # "doc#D7.K1.d" -> "doc#D7"
        for d in docs
        for v in d["versions"]
        if v["amended_by"]
    }
    out: list[Chunk] = []
    for d in docs:
        provisions = [
            p
            for p in (Provision(**p) for p in d["provisions"])
            if provision_id(p.document_id, p.article) not in commands
        ]
        kept = {p.id for p in provisions}
        versions = [
            Version(
                v["provision_id"],
                v["heading"],
                v["content"],
                date.fromisoformat(v["valid_from"]),
                date.fromisoformat(v["valid_to"]) if v["valid_to"] else None,
                v["amended_by"],
            )
            for v in d["versions"]
            if v["provision_id"] in kept
        ]
        out += chunk_document(d["document_id"], provisions, versions, count_tokens)
    return out
