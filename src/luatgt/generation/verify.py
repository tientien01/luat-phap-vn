"""Citation and number verification (SPEC §7.2 step 6, US-06 AC2): every
citation parses, exists and lies in the context; every amount the answer
states (VND, months, points) occurs in the context or a violation record."""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL, citation_attempts, parse_citations
from luatgt.generation.numbers import parse_amounts
from luatgt.ingest.extract import Violation

_RAW_ID = re.compile(r"\d+/\d{4}/[^\s#\]\[,;]+#D\w+(?:\.K\w+)?(?:\.\w+)?")


def raw_ids(text: str) -> list[str]:
    """Provision ids written as such: "[168/2024/NĐ-CP#D7.K7.c]"."""
    return _RAW_ID.findall(text)


@dataclass(frozen=True)
class Check:
    ok: bool
    problems: tuple[str, ...]


def _related(a: str, b: str) -> bool:
    """Same provision, or one is an ancestor of the other ("#D7.K7" / "#D7.K7.c")."""
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def _record_amounts(r: Violation) -> set[tuple[str, int]]:
    fines = (r.fine_min, r.fine_max, r.org_fine_min, r.org_fine_max)
    out = {("vnd", v) for v in fines if v is not None}
    out |= {
        ("months", v)
        for v in (r.suspension_min_months, r.suspension_max_months)
        if v is not None
    }
    if r.points_deducted is not None:
        out.add(("points", r.points_deducted))
    return out


def verify(
    answer: str,
    context: Sequence[Passage],
    corpus_ids: Collection[str],
    records: Sequence[Violation] = (),
) -> Check:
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
    elif REFUSAL.lower() not in answer.lower():
        # amounts must come from the cited sources (plan M5 step 5); an answer
        # citing nothing is checked against everything it was shown
        cites = list(dict.fromkeys(cited))

        def backs(ids: Sequence[str]) -> bool:
            return not cites or any(_related(c, i) for c in cites for i in ids)

        allowed: set[tuple[str, int]] = set()
        for p in context:
            if backs(p.provision_ids):
                allowed |= set(parse_amounts(p.text).ordered)
        for r in records:
            if backs([r.provision_id, *r.source_ids]):
                allowed |= _record_amounts(r)
        units = {"vnd": "đồng", "months": "tháng", "points": "điểm"}
        for kind, value in dict.fromkeys(parse_amounts(answer).ordered):
            if (kind, value) not in allowed:
                problems.append(f"con số không có trong nguồn: {value:,} {units[kind]}")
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
