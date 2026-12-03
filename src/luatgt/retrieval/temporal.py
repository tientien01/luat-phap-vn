"""The period a question asks about, read from its Vietnamese dates (plan M4
step 5): E3 keeps only chunks valid in it."""

import calendar
import re
from datetime import date

Period = tuple[date, date]  # inclusive

_DAY = re.compile(
    r"(?<![\d/.-])(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?![\d/-])"
    r"|ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})"
)
_MONTH = re.compile(r"tháng\s+(\d{1,2})\s*(?:/|năm\s+)(\d{4})(?!\d)")
_YEAR = re.compile(r"năm\s+(\d{4})(?!\d)")
_SINCE = re.compile(r"từ\s*$")
_UNTIL_NOW = re.compile(
    r"(?:đến|tới)\s+(?:nay|giờ|bây\s+giờ|hiện\s+nay|hiện\s+tại)(?!\w)"
)


def _day(y: str, m: str, d: str) -> date | None:
    try:
        return date(int(y), int(m), int(d))
    except ValueError:  # 31/02/2020
        return None


def _month(y: str, m: str) -> Period | None:
    if not 1 <= int(m) <= 12:
        return None
    last = calendar.monthrange(int(y), int(m))[1]
    return date(int(y), int(m), 1), date(int(y), int(m), last)


def _dates(text: str) -> list[tuple[int, Period]]:
    """(match start, period) of every date expression, most specific first:
    a matched span is blanked so "tháng 3 năm 2021" is not also a year."""
    found: list[tuple[int, Period]] = []

    def blank(m: re.Match[str]) -> str:
        return " " * len(m[0])

    for m in _DAY.finditer(text):
        d = _day(m[3], m[2], m[1]) if m[1] else _day(m[6], m[5], m[4])
        if d:
            found.append((m.start(), (d, d)))
    text = _DAY.sub(blank, text)
    for m in _MONTH.finditer(text):
        p = _month(m[2], m[1])
        if p:
            found.append((m.start(), p))
    text = _MONTH.sub(blank, text)
    for m in _YEAR.finditer(text):
        y = int(m[1])
        found.append((m.start(), (date(y, 1, 1), date(y, 12, 31))))
    return sorted(found)


def question_period(question: str, current: date) -> Period:
    text = question.lower()
    found = _dates(text)
    if not found:
        return current, current
    if _UNTIL_NOW.search(text):
        for start, (first, _) in found:
            if _SINCE.search(text[:start]):
                return first, current
    return min(p[0] for _, p in found), max(p[1] for _, p in found)


def overlaps(valid_from: date, valid_to: date | None, period: Period) -> bool:
    """A version [valid_from, valid_to) meets the inclusive period."""
    return valid_from <= period[1] and (valid_to is None or valid_to > period[0])
