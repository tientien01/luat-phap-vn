"""Accidents (plan realistic-questions). Some Clauses fine "vi phạm quy định tại
điểm ... khoản ... Điều này mà gây tai nạn giao thông": one graver violation that
replaces the one it points to. Their text names no act, so no search finds them;
the links are read from the text instead."""

import re
import unicodedata
from collections.abc import Sequence
from functools import cache

from luatgt.ingest.consolidate import parse_targets, provision_id
from luatgt.ingest.extract import Violation

_CLAUSE = re.compile(
    r"quy định tại .*gây tai nạn giao thông", re.IGNORECASE | re.DOTALL
)
_ACCIDENT = re.compile(
    r"\b(?:tai nạn|va chạm|va quẹt|tông|đâm(?! ra)|húc|quẹt|quệt|đụng(?! đâu)"
    r"|cán(?! bộ))\b",
    re.IGNORECASE,
)
# "không gây tai nạn", "không đụng ai", "không có người bị thương nặng"
_DENIED = re.compile(
    r"\b(?:không|ko|chưa|chẳng)\s+"
    r"(?:(?:hề|có|ai|gây|ra|xảy ra|người|bị|làm|nào)\s+)*"
    r"(?:tai nạn|va chạm|tông|đâm|đụng|quẹt|bị thương|thương tích|chấn thương|chết"
    r"|tử vong)(?:\s+nặng)?",
    re.IGNORECASE,
)
_DEATH = re.compile(
    r"\b(?:tử vong|tử nạn|thiệt mạng|nguy kịch|không qua khỏi|qua đời"
    r"|(?:bị thương|thương tích|chấn thương) nặng)\b"
    r"|\b(?:người|nạn nhân)(?: ta| đó)? đã mất(?=\s*(?:[.,?!]|$))"
    r"|\b(?:người|nạn nhân|họ|làm|gây|tông|đâm|đụng|cán)\b[^.?!,]{0,25}\bchết\b"
    r"(?!\s*máy)",
    re.IGNORECASE,
)
CRIMINAL_NOTE = (
    "Vụ tai nạn có người chết hoặc bị thương nặng có thể bị xử lý hình sự. Hệ thống "
    "chỉ có dữ liệu về xử phạt hành chính, nên bạn cần hỏi cơ quan công an hoặc luật sư."
)


def _told(question: str) -> str:
    """`question` without what it says did not happen."""
    return _DENIED.sub(" ", unicodedata.normalize("NFC", question))


def mentions_accident(question: str) -> bool:
    return _ACCIDENT.search(_told(question)) is not None


def with_criminal_note(text: str, question: str) -> str:
    """`text` with a note when the question tells of a death or a serious
    injury: the data holds administrative fines only."""
    if _DEATH.search(_told(question)) is None:
        return text
    return f"{text.rstrip()}\n\n{CRIMINAL_NOTE}"


@cache  # records are fixed per process, so the cache is bounded by them
def replaced_ids(r: Violation) -> tuple[str, ...]:
    """The provisions an accident Clause points to; () for any other record."""
    text = unicodedata.normalize("NFC", r.behavior_text)
    m = _CLAUSE.search(text)
    if m is None:
        return ()
    article = r.provision_id.partition("#")[2].split(".")[0].removeprefix("D")
    targets, _ = parse_targets(text[m.start() :], article)
    return tuple(
        provision_id(r.document_id, a, c, p)
        for a, c, p in targets
        if a == article and c is not None  # "Điều này" alone is not a target
    )


def replaces(graver: Violation, base: Violation) -> bool:
    """`graver` is what `base` becomes when it causes an accident."""
    return (
        graver.vehicle_type == base.vehicle_type
        and graver.valid_from < (base.valid_to or graver.valid_from.max)
        and base.valid_from < (graver.valid_to or base.valid_from.max)
        and any(
            base.provision_id == t or base.provision_id.startswith(t + ".")
            for t in replaced_ids(graver)
        )
    )


def graver_records(base: Violation, records: Sequence[Violation]) -> list[Violation]:
    return [r for r in records if replaced_ids(r) and replaces(r, base)]


def counted_twice(records: Sequence[Violation]) -> list[tuple[Violation, Violation]]:
    """(base, graver) pairs among `records`: one act, fined once."""
    return [(b, g) for g in records for b in records if b is not g and replaces(g, b)]
