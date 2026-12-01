"""Provisions and their versions over time (SPEC §4, §6).

A provision is an Article, Clause or Point; its id follows SPEC §6:
`<document id>#D<article>[.K<clause>[.<point>]]`, e.g. `100/2019/NĐ-CP#D6.K5.a`.
"""

from dataclasses import dataclass

from luatgt.ingest.parse import Article


@dataclass(frozen=True)
class Provision:
    id: str
    document_id: str
    article: str
    clause: str | None
    point: str | None
    parent_id: str | None
    heading: str  # Article title; empty for clauses and points
    text: str


def provision_id(
    doc_id: str, article: str, clause: str | None = None, point: str | None = None
) -> str:
    pid = f"{doc_id}#D{article}"
    if clause is not None:
        pid += f".K{clause}"
    if point is not None:
        pid += f".{point}"
    return pid


def flatten(doc_id: str, articles: list[Article]) -> list[Provision]:
    """Provisions in reading order: each Article, then its clauses and points."""
    out: list[Provision] = []
    for a in articles:
        art = str(a.number)
        aid = provision_id(doc_id, art)
        out.append(Provision(aid, doc_id, art, None, None, None, a.title, a.text))
        for c in a.clauses:
            cl = str(c.number)
            cid = provision_id(doc_id, art, cl)
            out.append(Provision(cid, doc_id, art, cl, None, aid, "", c.text))
            for p in c.points:
                pid = provision_id(doc_id, art, cl, p.label)
                out.append(Provision(pid, doc_id, art, cl, p.label, cid, "", p.text))
    return out
