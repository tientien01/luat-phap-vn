"""The period a question asks about, read from its Vietnamese dates (plan M4
step 5): E3 keeps only chunks valid in it."""

import calendar
import re
from datetime import date, timedelta

Period = tuple[date, date]  # inclusive

_DAY = re.compile(
    r"(?<![\d/.-])(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})(?![\d/-])"
    r"|ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})"
)
_MONTH = re.compile(r"tháng\s+(\d{1,2})\s*(?:/|năm\s+)(\d{4})(?!\d)")
_YEAR = re.compile(r"năm\s+(\d{4})(?!\d)")
# "từ 2022", "từ 3/2021", "đến 5/2023": bare years and months only after these
_BARE_MONTH = re.compile(
    r"(?:(?<=từ )|(?<=đến )|(?<=tới )|(?<=hồi )|(?<!\w)t)(\d{1,2})/(\d{4})(?![\d/])"
)
_BARE_YEAR = re.compile(r"(?:(?<=từ )|(?<=đến )|(?<=tới )|(?<=hồi ))(\d{4})(?![\d/])")
# "sinh năm 2010", "mua xe từ năm 2019", "bằng hết hạn từ 3/2025": the date
# describes a person, a vehicle or a paper, not the violation
_DESCRIBES = re.compile(
    r"(?<!\w)(?:sinh|sn|đời|sản xuất|sx|mua|đăng ký|cấp|hết hạn)"
    r"(?:\s+(?!(?:bị|phạt|vi|chạy|lái|điều|vượt|không|mà|thì|từ|vào|hồi)\b)[^\s,.;?!]+){0,4}"
    r"\s+(?:(?:từ|vào|hồi)\s+)?(?:ngày\s+)?$"
)
_STREET = re.compile(r"(?:đường|phố|đại lộ|cầu)\s+$")  # "đường 3/2", "đường 30/4/75"
# "hơn 20 năm rồi", "cả năm rồi", "hai năm trước" name no single year
_NO_COUNT = "".join(
    rf"(?<!{w} )"
    for w in (
        r"\d", "các", "mấy", "vài", "những", "cả", "hơn", "gần", "nửa", "một", "hai",
        "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín", "mười", "chục", "mỗi", "hàng",
    )
)  # fmt: skip
_LAST_YEAR = rf"(năm\s+ngoái|{_NO_COUNT}năm\s+(?:trước|rồi))"
_RELATIVE = re.compile(
    rf"(?:tháng\s+(\d{{1,2}})\s+)?(?:{_LAST_YEAR}|(năm\s+kia))(?!\w)"
    rf"|({_NO_COUNT}tháng\s+(?:trước|rồi))(?!\w)"
    r"|hôm\s+(qua|kia)(?!\w)"
)
# "Luật ... năm 2024"; a numbered document ("Nghị định 100/2019/NĐ-CP, ... năm
# 2023") carries no year in its name, so a digit ends the name
_DOC_NAME = re.compile(r"(?:luật|nghị định|bộ luật)[^.;?\d]{0,80}$")
_SINCE = re.compile(r"từ\s*(?:ngày\s*)?$")
_UNTIL_NOW = re.compile(
    r"(?:đến|tới)\s+(?:nay|giờ|bây\s+giờ|hiện\s+nay|hiện\s+tại)(?!\w)"
)


def _day(y: str, m: str, d: str) -> date | None:
    try:
        return date(int(y), int(m), int(d))
    except ValueError:  # 31/02/2020
        return None


def _month(y: str, m: str) -> Period | None:
    if not 1 <= int(m) <= 12 or int(y) < 1:
        return None
    last = calendar.monthrange(int(y), int(m))[1]
    return date(int(y), int(m), 1), date(int(y), int(m), last)


def _relative(m: re.Match[str], current: date) -> Period | None:
    if m[5]:
        day = current - timedelta(days=1 if m[5] == "qua" else 2)
        return day, day
    if m[4]:
        last = current.replace(day=1) - timedelta(days=1)
        return last.replace(day=1), last
    year = current.year - (1 if m[2] else 2)
    if m[1]:
        return _month(str(year), m[1])
    return date(year, 1, 1), date(year, 12, 31)


def _dates(text: str, current: date) -> list[tuple[int, Period]]:
    """(match start, period) of every date expression, most specific first:
    a matched span is blanked so "tháng 3 năm 2021" is not also a year."""
    found: list[tuple[int, Period]] = []

    def blank(m: re.Match[str]) -> str:
        return " " * len(m[0])

    def describes(m: re.Match[str]) -> bool:
        return _DESCRIBES.search(text[: m.start()]) is not None

    for m in _RELATIVE.finditer(text):
        if not describes(m) and (p := _relative(m, current)):
            found.append((m.start(), p))
    text = _RELATIVE.sub(blank, text)
    for m in _DAY.finditer(text):
        year = m[3] if m[3] is None or len(m[3]) == 4 else f"20{m[3]}"
        d = _day(year, m[2], m[1]) if m[1] else _day(m[6], m[5], m[4])
        short = m[3] is not None and len(m[3]) == 2
        if short and not "13" <= m[3] <= "39":  # no two-digit year of the corpus
            continue
        if d and not describes(m) and not _STREET.search(text[: m.start()]):
            found.append((m.start(), (d, d)))
    text = _DAY.sub(blank, text)
    for pattern in (_MONTH, _BARE_MONTH):
        for m in pattern.finditer(text):
            p = _month(m[2], m[1])
            if p and not describes(m):
                found.append((m.start(), p))
        text = pattern.sub(blank, text)
    for pattern in (_YEAR, _BARE_YEAR):
        for m in pattern.finditer(text):
            y = int(m[1])
            if y >= 1 and not (_DOC_NAME.search(text[: m.start()]) or describes(m)):
                found.append((m.start(), (date(y, 1, 1), date(y, 12, 31))))
        text = pattern.sub(blank, text)
    return sorted(found)


def has_date(question: str) -> bool:
    """The question names a date `question_period` reads."""
    return bool(_dates(question.lower(), date(2000, 1, 1)))  # any day will do


def question_period(question: str, current: date) -> Period:
    text = question.lower()
    found = _dates(text, current)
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
