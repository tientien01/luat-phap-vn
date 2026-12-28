"""Claims beyond fines, months and points that still need a source (plan
realistic-questions): speeds, alcohol levels, days, prison, and a licence
suspension or points deduction stated without its number."""

import re
import unicodedata
from collections.abc import Sequence
from decimal import Decimal

from luatgt.ingest.extract import Violation

_UNITS = (
    ("km/h", r"km\s*/\s*(?:h|giờ)\b"),
    ("miligam", r"(?:mg|miligam|miligram)\b"),
    ("ngày", r"ngày\b(?!\s*\d)"),
)
_NUMBER = r"(?<![\d.,/])(\d+(?:[.,]\d+)?)"
# "từ 10 đến (dưới) 20 km/h": the first number takes the unit of the second
_QUANTITY = [
    (
        unit,
        re.compile(
            rf"(?:{_NUMBER}\s*(?:đến|tới|[-–])\s*(?:dưới\s+)?)?{_NUMBER}\s*{word}",
            re.IGNORECASE,
        ),
    )
    for unit, word in _UNITS
]
_PRISON = re.compile(r"\b(?:phạt|ngồi|đi|án|bị) tù\b", re.IGNORECASE)
_SUSPENDED = re.compile(
    r"\btước (?:quyền sử dụng )?(?:giấy phép|bằng|gplx)", re.IGNORECASE
)
_POINTS = re.compile(r"\btrừ điểm", re.IGNORECASE)
_DENIED = re.compile(r"\b(?:không|chưa|chẳng)\b[^.,;:\n]{0,30}$", re.IGNORECASE)
_BARE_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def quantities(text: str) -> dict[tuple[str, Decimal], str]:
    """(unit, value) -> as written; "07 ngày" equals "7 ngày"."""
    out: dict[tuple[str, Decimal], str] = {}
    for unit, pattern in _QUANTITY:
        for m in pattern.finditer(_nfc(text)):
            for raw in (m[1], m[2]):
                if raw is not None:
                    value = Decimal(raw.replace(",", "."))
                    out.setdefault((unit, value), f"{raw} {unit}")
    return out


def _claims(pattern: re.Pattern[str], text: str) -> bool:
    """`text` states it, outside a "không ..." in the same clause."""
    return any(
        _DENIED.search(text[: m.start()]) is None for m in pattern.finditer(text)
    )


def _given(question: str) -> set[Decimal]:
    """The numbers the user gave, with or without a unit ("chạy 68 trong khu 60"),
    and how far apart they are ("vượt 8 km/h")."""
    found = [Decimal(n.replace(",", ".")) for n in _BARE_NUMBER.findall(question)]
    return {*found, *(abs(a - b) for a in found for b in found if a != b)}


def unsourced(
    answer: str,
    sources: Sequence[str],
    records: Sequence[Violation],
    question: str = "",
) -> list[str]:
    """The claims of `answer` no source or record backs, as problems. The
    question backs the quantities the user gave, never a penalty: asking "có bị
    phạt tù không" is no source for prison."""
    answer = _nfc(answer)
    texts = [_nfc(s) for s in sources]
    for r in records:
        texts += [_nfc(r.behavior_text), *map(_nfc, r.other_penalties)]
        texts += [_nfc(r.applies_to)] if r.applies_to else []
    whole = "\n".join(texts)
    known, given = quantities(whole), _given(_nfc(question))
    found = [
        f"con số không có trong nguồn: {shown}"
        for key, shown in quantities(answer).items()
        if key not in known and key[1] not in given
    ]
    if _claims(_PRISON, answer) and not _PRISON.search(whole):
        found.append("hình phạt tù không có trong nguồn")
    if (
        _claims(_SUSPENDED, answer)
        and not _SUSPENDED.search(whole)
        and all(r.suspension_max_months is None for r in records)
    ):
        found.append("việc tước giấy phép lái xe không có trong nguồn")
    if (
        _claims(_POINTS, answer)
        and not _POINTS.search(whole)
        and all(r.points_deducted is None for r in records)
    ):
        found.append("việc trừ điểm không có trong nguồn")
    return found
