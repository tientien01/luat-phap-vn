"""Citation and number verification (SPEC §7.2 step 6, US-06 AC2): every
citation parses, exists and lies in the context; every amount the answer
states (VND, months, points) occurs in the context or a violation record
cited in its own sentence; a substantive answer cites something."""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL, citation_attempts, parse_citations
from luatgt.generation.claims import unsourced
from luatgt.generation.numbers import parse_amounts
from luatgt.ingest.extract import Violation

# A sentence ends at [.!?] (closing markdown or brackets allowed) before a
# space, at a blank line, at a line break before a list item, or at any line
# break once the sentence holds a citation; "800.000" and a line wrapped
# mid-sentence ("900.000\nđồng", "khoản 9 và\nđiểm b ...") stay whole.
_SENTENCE_END = re.compile(
    r"[.!?][*_)\"\]]*(?=\s|$)|\n[ \t]*\n|\n(?=[ \t]*(?:[-*•]|\d+[.)])\s)|(?P<wrap>\n)"
)
# shortcut: a fixed list of place abbreviations; extend when answers use others
_ABBREVIATIONS = {"TP", "Tp", "TX", "Q", "P", "X", "H", "TT"}
_LAST_WORD = re.compile(r"(\w+)$")
_RAW_ID = re.compile(r"\d+/\d{4}/[^\s#\]\[,;]+#D\w+(?:\.K\w+)?(?:\.\w+)?")


def raw_ids(text: str) -> list[str]:
    """Provision ids written as such: "[168/2024/NĐ-CP#D7.K7.c]"."""
    return _RAW_ID.findall(text)


def says_refusal(text: str) -> bool:
    """The model found no basis: it opens with the refusal wording, or uses it
    and cites nothing, so what it claims around it has no source. With a
    citation it is a partial answer (one act found, another not)."""
    found = text.strip().upper()
    if REFUSAL not in found:
        return False
    return found.startswith(REFUSAL) or not (parse_citations(text) + raw_ids(text))


@dataclass(frozen=True)
class Check:
    ok: bool
    problems: tuple[str, ...]


def _related(a: str, b: str) -> bool:
    """Same provision, or one is an ancestor of the other ("#D7.K7" / "#D7.K7.c")."""
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def sentences(text: str) -> list[str]:
    out: list[str] = []
    start = 0
    for m in _SENTENCE_END.finditer(text):
        word = _LAST_WORD.search(text, start, m.start())
        if text[m.start()] == "." and word and word[1] in _ABBREVIATIONS:
            continue
        piece = text[start : m.start()]
        if m.lastgroup == "wrap" and not (parse_citations(piece) or raw_ids(piece)):
            continue
        out.append(text[start : m.end()])
        start = m.end()
    return [*out, text[start:]]


def _allowed(
    cites: Sequence[str], context: Sequence[Passage], records: Sequence[Violation]
) -> set[tuple[str, int]]:
    """Amounts in the sources the citations point to; no citation → all. A
    record's fine comes from its own provision; its suspension and points may
    come from its source provisions too."""

    def backs(ids: Sequence[str]) -> bool:
        return not cites or any(_related(c, i) for c in cites for i in ids)

    out: set[tuple[str, int]] = set()
    for p in context:
        if backs(p.provision_ids):
            out |= set(parse_amounts(p.text).ordered)
    for r in records:
        if backs([r.provision_id]):
            fines = (r.fine_min, r.fine_max, r.org_fine_min, r.org_fine_max)
            out |= {("vnd", v) for v in fines if v is not None}
        if backs([r.provision_id, *r.source_ids]):
            months = (r.suspension_min_months, r.suspension_max_months)
            out |= {("months", v) for v in months if v is not None}
            if r.points_deducted is not None:
                out.add(("points", r.points_deducted))
    return out


def verify(
    answer: str,
    context: Sequence[Passage],
    corpus_ids: Collection[str],
    records: Sequence[Violation] = (),
    question: str = "",
    sources: Sequence[str] = (),
) -> Check:
    """`question` and `sources` (texts the run read) back claims other than
    amounts: a speed the user gave, the days a searched provision sets."""
    problems: list[str] = []
    in_context = [pid for p in context for pid in p.provision_ids]
    # natural citations, plus raw ids ("[168/2024/NĐ-CP#D7.K7.c]", §7.2 step 5)
    cited = parse_citations(answer) + raw_ids(answer)
    for cid in dict.fromkeys(cited):
        if cid not in corpus_ids:
            problems.append(f"trích dẫn không tồn tại: {cid}")
        elif not any(_related(cid, pid) for pid in in_context):
            problems.append(f"trích dẫn không có trong ngữ cảnh: {cid}")
    if n := citation_attempts(answer):
        problems.append(f"{n} trích dẫn thiếu số hiệu văn bản (ví dụ 168/2024/NĐ-CP)")
    if not answer.strip():
        problems.append("câu trả lời rỗng")
    else:
        cites = list(dict.fromkeys(cited))
        if not cites and REFUSAL.lower() not in answer.lower():
            problems.append("câu trả lời không có trích dẫn nào")
        units = {"vnd": "đồng", "months": "tháng", "points": "điểm"}
        # refusal wording exempts no amount from its check
        for sentence in sentences(answer):
            # an amount must come from a source its own sentence cites; a
            # sentence citing nothing is checked against all the answer cites
            own = parse_citations(sentence) + raw_ids(sentence) or cites
            allowed = _allowed(own, context, records)
            for kind, value in dict.fromkeys(parse_amounts(sentence).ordered):
                if (kind, value) not in allowed:
                    problems.append(
                        f"con số không có trong nguồn: {value:,} {units[kind]}"
                    )
        texts = [*(p.text for p in context), *sources]
        problems += unsourced(answer, texts, records, question)
    return Check(not problems, tuple(problems))


def retry_messages(
    prompt: list[dict[str, str]], answer: str, check: Check
) -> list[dict[str, str]]:
    issues = "\n".join(f"- {p}" for p in check.problems)
    return [
        *prompt,
        {"role": "assistant", "content": answer},
        {
            "role": "user",
            "content": "Câu trả lời trên có lỗi:\n"
            + issues
            + "\nHãy trả lời lại, chỉ dùng các điều khoản và con số có trong "
            "các đoạn đã cho, trích dẫn đầy đủ số hiệu văn bản.",
        },
    ]
