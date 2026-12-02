"""Fines, licence-suspension months and licence points in answer text (SPEC §11.4)."""

import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Amounts:
    vnd: frozenset[int]
    months: frozenset[int]
    points: frozenset[int]
    malformed: tuple[str, ...]
    # (kind, value) in text order; kind is vnd, months or points
    ordered: tuple[tuple[str, int], ...] = field(default=(), compare=False)


_VND = {"đồng": 1, "vnđ": 1, "vnd": 1, "đ": 1, "nghìn": 1_000, "ngàn": 1_000}
_VND |= {"triệu": 1_000_000, "tỷ": 1_000_000_000, "tỉ": 1_000_000_000}
# "điểm" followed by a single letter is a citation ("2 điểm a"), not points
_UNIT = r"đồng|vnđ|vnd|đ|nghìn|ngàn|triệu|tỷ|tỉ|tháng|điểm(?!\s+[a-zđ]\b)"
_NUM = re.compile(rf"(\d+(?:[.,]\d+)*)\s*({_UNIT})?\b", re.IGNORECASE)
# a unitless number joined to the next one by this takes its unit: "4 đến 6 triệu"
_RANGE = re.compile(r"\s*(?:-|–|đến|tới)\s*", re.IGNORECASE)
_DATE = re.compile(r"ngày\s*$", re.IGNORECASE)
_DATE_AFTER = re.compile(r"\s*\d{1,2}\s*(?:năm|/)", re.IGNORECASE)  # "tháng 01 năm"
# a unitless number after these is a citation or a year, never a range end
_CITE_WORD = re.compile(r"(?:điều|khoản|điểm|năm|số)\s*$", re.IGNORECASE)
_MULTIPLIERS = {"nghìn", "ngàn", "triệu", "tỷ", "tỉ"}


def _number(s: str, unit: str) -> Decimal | None:
    """Vietnamese '4.000.000' / '0,8' and English '1,000,000' / '1.5 triệu'.

    The last separator is a decimal mark when separators are mixed, or when it
    is the only one and is not followed by exactly 3 digits (a dot decimal only
    before a multiplier: '1.5 triệu'). Otherwise every group after the first
    must be 3 digits (thousands); None when not ('12.000.0000')."""
    seps = [c for c in s if c in ".,"]
    whole, frac = s, ""
    if seps and (len(set(seps)) > 1 or len(seps) == 1):
        head, _, tail = s.rpartition(seps[-1])
        mixed = len(set(seps)) > 1
        if mixed or (len(tail) != 3 and (seps[-1] == "," or unit in _MULTIPLIERS)):
            whole, frac = head, tail
    head, *groups = re.split(r"[.,]", whole)
    if groups and (len(head) > 3 or any(len(g) != 3 for g in groups)):
        return None
    return Decimal("".join([head, *groups]) + ("." + frac if frac else ""))


def parse_amounts(text: str) -> Amounts:
    text = unicodedata.normalize("NFC", text)
    matches = list(_NUM.finditer(text))
    malformed: list[str] = []
    ordered: list[tuple[str, int]] = []
    for i, m in enumerate(matches):
        unit = m[2]
        borrowed = False
        if unit is None and _CITE_WORD.search(text, 0, m.start()):
            continue
        if unit is None and i + 1 < len(matches):
            nxt = matches[i + 1]
            if _RANGE.fullmatch(text, m.end(), nxt.start()):
                unit, borrowed = nxt[2], True
        if unit is None:
            continue
        unit = unit.lower()
        if unit == "tháng" and (
            _DATE.search(text, 0, m.start()) or _DATE_AFTER.match(text, m.end())
        ):
            continue  # a date: "ngày 01 tháng 01", "01 tháng 01 năm 2025"
        value = _number(m[1], unit)
        if borrowed and unit in _MULTIPLIERS and value is not None and value >= 1000:
            unit = "đồng"  # "800.000 đến 1 triệu": the start is already in đồng
        if value is None:
            malformed.append(m[0])
            continue
        kind = {"tháng": "months", "điểm": "points"}.get(unit, "vnd")
        ordered.append((kind, int(value * _VND.get(unit, 1))))

    def of(kind: str) -> frozenset[int]:
        return frozenset(v for k, v in ordered if k == kind)

    return Amounts(
        of("vnd"), of("months"), of("points"), tuple(malformed), tuple(ordered)
    )
