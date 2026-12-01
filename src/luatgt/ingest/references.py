"""Internal references between provisions (SPEC §5.2 item 3, §6 `references_`).

"hành vi quy định tại điểm b khoản 1 Điều này" and "khoản 2 Điều 5 Nghị
định này" become edges to provisions of the same document. References to
other documents ("Điều 6 Luật Xử lý vi phạm hành chính") are counted but not
resolved in v1; they go to manual review.
"""

import re
from dataclasses import dataclass

from luatgt.ingest.consolidate import _TOKEN, Consolidation, parse_targets, provision_id

# "Điều 23 (điểm l khoản 3)" reads as "điểm l khoản 3 Điều 23"
_PAREN = re.compile(r"Điều (\d+[a-zđ]?) \(([^()]*)\)")
# separators inside one reference, incl. a parenthetical ("điểm d (trong
# trường hợp ...) khoản 4")
_GAP = re.compile(r"^[\s,;]*(?:\([^()]*\))?[\s,;]*(?:và|hoặc|của|tại)?[\s,;]*$")
# Anything not followed by another document's name is internal: "Nghị định
# này", "Điều này" and a bare "khoản 2" all mean this document.
_EXTERNAL = re.compile(
    r"^\s*(?:của\s+)?(?:(?:Nghị định|Luật|Thông tư|Nghị quyết|Bộ luật) (?:số|[A-ZĐ])"
    r"|Luật\b(?!\s+này))"  # "Điều 13 của Luật này" is this law
)


@dataclass(frozen=True)
class Reference:
    from_provision: str
    to_provision: str
    resolved: bool  # target exists in the same document
    text: str  # the referring phrase


@dataclass(frozen=True)
class External:
    from_provision: str
    text: str


def _spans(text: str) -> list[tuple[int, int]]:
    """Runs of target tokens joined only by separators ("điểm a, b khoản 2;
    khoản 3 Điều 5")."""
    spans: list[tuple[int, int]] = []
    for m in _TOKEN.finditer(text):
        if m["bare"] and not spans:
            continue
        if spans and _GAP.match(text[spans[-1][1] : m.start()]):
            spans[-1] = (spans[-1][0], m.end())
        elif not m["bare"]:
            spans.append((m.start(), m.end()))
    return spans


_QUOTED = re.compile(r"“[^“”]*(?:“[^“”]*”[^“”]*)*”")


def extract(
    doc_id: str, from_id: str, article: str, text: str, clause: str | None = None
) -> tuple[list[Reference], list[External]]:
    """References in one provision's text; `article` resolves "Điều này" and
    units with no Article (a bare "khoản 2" means this Article), `clause`
    resolves "khoản này". Quoted text is skipped: in an amending document it
    belongs to the amended document and is read after consolidation."""
    text = _QUOTED.sub("“”", text)
    if clause is not None:
        text = re.sub(r"\b[Kk]hoản này\b", f"khoản {clause}", text)
    text = _PAREN.sub(lambda m: f"{m[2]} Điều {m[1]}", text)
    refs: list[Reference] = []
    ext: list[External] = []
    for s, e in _spans(text):
        phrase, after = text[s:e], text[e : e + 40]
        if _EXTERNAL.match(after):
            ext.append(External(from_id, phrase + after))
            continue
        targets, _ = parse_targets(phrase, article)
        for t in targets:
            to = provision_id(doc_id, *t)
            if to != from_id:
                refs.append(Reference(from_id, to, False, phrase))
    return refs, ext


def document_references(
    cons: Consolidation,
    skip_articles: set[str] = frozenset(),  # type: ignore[assignment]
) -> tuple[list[Reference], list[External]]:
    """References from every version of every provision, deduplicated, with
    `resolved` set when the target provision exists. `skip_articles` holds
    amending Articles, whose text names targets of commands, not references."""
    seen: dict[tuple[str, str], Reference] = {}
    ext: list[External] = []
    for v in cons.versions:
        p = cons.provisions[v.provision_id]
        if p.article in skip_articles:
            continue
        refs, ex = extract(p.document_id, p.id, p.article, v.content, p.clause)
        ext += ex
        for r in refs:
            seen.setdefault((r.from_provision, r.to_provision), r)
    return [
        Reference(
            r.from_provision, r.to_provision, r.to_provision in cons.provisions, r.text
        )
        for r in seen.values()
    ], ext
