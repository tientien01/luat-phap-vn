"""Citations in answer text: parsed provision ids and unparseable attempts
(SPEC §11.2), shared by the answer pipeline and the eval metrics."""

import re
import unicodedata

from luatgt.ingest.consolidate import provision_id

REFUSAL = "KHÔNG TÌM THẤY QUY ĐỊNH"

_SEP = r"\s*,?\s*"
_CITATION = re.compile(
    # "điểm a, b" / "điểm a và điểm b" -> several points of one clause
    rf"(?:điểm\s+([a-zđ](?:\s*(?:,|và)\s*(?:điểm\s+)?[a-zđ]\b)*){_SEP})?"
    # "khoản 7a", "Điều 23a": inserted clauses/articles keep their letter
    rf"(?:khoản\s+(\d+[a-zđ]?){_SEP})?điều\s+(\d+[a-zđ]?){_SEP}(?:của\s+)?"
    r"(?:nghị\s+định|luật|thông\s+tư|quyết\s+định)"
    # an optional document name before the number: "Luật Trật tự, an toàn ... số"
    r"(?:\s+[^\d\n.;]{1,80}?)?\s+(?:số\s+)?"
    r"(\d+/\d{4}/[a-zđ0-9]+(?:-[a-zđ0-9]+)*)",
    re.IGNORECASE,
)


_POINTS = r"điểm\s+[a-zđ](?:\s*(?:,|và)\s*(?:điểm\s+)?[a-zđ]\b)*"
_UNIT = re.compile(rf"(?:({_POINTS}){_SEP})?khoản\s+(\d+[a-zđ]?)", re.IGNORECASE)
# units sharing the next citation's Article: "điểm b khoản 9 và <citation>"
_LEAD_UNITS = re.compile(
    rf"(?:(?:{_POINTS}{_SEP})?khoản\s+\d+[a-zđ]?\s*(?:,|và|;)\s*)+$", re.IGNORECASE
)


def _ids(doc: str, article: str, clause: str | None, points: str | None) -> list[str]:
    # single letters only: "điểm" itself never matches
    letters: list[str | None] = (
        list(re.findall(r"\b([a-zđ])\b", points.lower())) if points else [None]
    )
    return [provision_id(doc, article, clause, p) for p in letters]


def parse_citations(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text)
    out: list[str] = []
    for m in _CITATION.finditer(text):
        points, clause, article, doc = m.groups()
        doc = re.sub(r"\bND\b", "NĐ", doc.upper())
        if lead := _LEAD_UNITS.search(text, 0, m.start()):
            for u in _UNIT.finditer(lead.group()):
                out += _ids(doc, article, u[2], u[1])
        out += _ids(doc, article, clause, points)
    return out


_ARTICLE = re.compile(r"điều\s+\d+[a-zđ]?", re.IGNORECASE)
_DOC_NUMBER = re.compile(r"\d+/\d{4}/[a-zđ]", re.IGNORECASE)
_SEGMENT_END = re.compile(r"[\n;]|[.!?](?=\s|$)")


def citation_attempts(text: str) -> int:
    """Article mentions that are no parsed citation and have no document number
    after them in their segment ("Điều 7 Nghị định 168"). A mention followed by
    one ("Điều 3 và khoản 1 Điều 47 Luật 36/2024/QH15") is a list the parser
    does not split, so it is not counted against the answer."""
    text = unicodedata.normalize("NFC", text)
    parsed = [m.span() for m in _CITATION.finditer(text)]
    count = 0
    for m in _ARTICLE.finditer(text):
        if any(a <= m.start() < b for a, b in parsed):
            continue
        end = _SEGMENT_END.search(text, m.end())
        if not _DOC_NUMBER.search(text, m.end(), end.start() if end else len(text)):
            count += 1
    return count
