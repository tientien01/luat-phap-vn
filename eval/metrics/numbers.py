"""Fines, licence-suspension months and licence points in answer text (SPEC §11.4)."""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Amounts:
    vnd: frozenset[int]
    months: frozenset[int]
    points: frozenset[int]
    malformed: tuple[str, ...]


_VND = {"đồng": 1, "vnđ": 1, "vnd": 1, "nghìn": 1_000, "ngàn": 1_000}
_VND |= {"triệu": 1_000_000, "tỷ": 1_000_000_000, "tỉ": 1_000_000_000}
# "điểm" followed by a single letter is a citation ("2 điểm a"), not points
_UNIT = r"đồng|vnđ|vnd|nghìn|ngàn|triệu|tỷ|tỉ|tháng|điểm(?!\s+[a-zđ]\b)"
_NUM = re.compile(rf"(\d+(?:[.,]\d+)*)\s*({_UNIT})?\b", re.IGNORECASE)
# a unitless number joined to the next one by this takes its unit: "4 đến 6 triệu"
_RANGE = re.compile(r"\s*(?:-|–|đến|tới)\s*", re.IGNORECASE)
_DATE = re.compile(r"ngày\s*$", re.IGNORECASE)


def _number(s: str) -> Decimal | None:
    """'4.000.000' -> 4000000, '0,8' -> 0.8; None when dot groups are not 3 digits."""
    head, *groups = s.split(".")
    if groups and (len(head) > 3 or any(len(g.split(",")[0]) != 3 for g in groups)):
        return None
    return Decimal(s.replace(".", "").replace(",", "."))


def parse_amounts(text: str) -> Amounts:
    text = unicodedata.normalize("NFC", text)
    matches = list(_NUM.finditer(text))
    vnd: set[int] = set()
    months: set[int] = set()
    points: set[int] = set()
    malformed: list[str] = []
    for i, m in enumerate(matches):
        unit = m[2]
        if unit is None and i + 1 < len(matches):
            nxt = matches[i + 1]
            if _RANGE.fullmatch(text, m.end(), nxt.start()):
                unit = nxt[2]
        if unit is None:
            continue
        unit = unit.lower()
        if unit == "tháng" and _DATE.search(text, 0, m.start()):
            continue  # a date: "ngày 01 tháng 01"
        value = _number(m[1])
        if value is None:
            malformed.append(m[0])
        elif unit == "tháng":
            months.add(int(value))
        elif unit == "điểm":
            points.add(int(value))
        else:
            vnd.add(int(value * _VND[unit]))
    return Amounts(
        frozenset(vnd), frozenset(months), frozenset(points), tuple(malformed)
    )
