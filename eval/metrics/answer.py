"""Answer metrics: citations, Fine Accuracy, refusal (SPEC §11.4, §11.5)."""

import os
import re
import unicodedata
from collections.abc import Collection, Sequence
from datetime import date
from typing import Any

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

from eval.metrics.numbers import parse_amounts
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


def parse_citations(text: str) -> list[str]:
    out: list[str] = []
    for m in _CITATION.finditer(unicodedata.normalize("NFC", text)):
        points, clause, article, doc = m.groups()
        doc = re.sub(r"\bND\b", "NĐ", doc.upper())
        letters: list[str | None] = (
            list(re.findall(r"\b([a-zđ])\b", points.lower())) if points else [None]
        )
        out += [provision_id(doc, article, clause, p) for p in letters]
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


def citation_matches(pred: str, gold: str) -> bool:
    return pred == gold or pred.startswith(gold + ".")


def citation_precision(
    pred: Sequence[str], gold: Collection[str], unparsed: int = 0
) -> float | None:
    """Unparsed citation attempts count as wrong citations (M3 review P2)."""
    if not pred and not unparsed:
        return None
    hits = sum(any(citation_matches(p, g) for g in gold) for p in pred)
    return hits / (len(pred) + unparsed)


def citation_recall(pred: Sequence[str], gold: Collection[str]) -> float | None:
    if not gold:
        return None
    return sum(any(citation_matches(p, g) for p in pred) for g in gold) / len(gold)


def fine_correct(answer: str, gold_answer: str) -> bool | None:
    a, g = parse_amounts(answer), parse_amounts(gold_answer)
    kinds = [(g.vnd, a.vnd), (g.months, a.months), (g.points, a.points)]
    checked = [want == got for want, got in kinds if want]
    return all(checked) if checked else None


_PERIOD = re.compile(r"Từ (\d{4}-\d{2}-\d{2})[^:]*:")  # gold: "Từ 2025-01-01 đến …:"
_DATE = re.compile(
    r"\b(\d{1,2})\s*[/-]\s*(\d{1,2})\s*[/-]\s*(\d{4})\b"  # 01/7/2024
    r"|\b(\d{4})-(\d{2})-(\d{2})\b"
    r"|ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})",
    re.IGNORECASE,
)


def stated_dates(text: str) -> set[date]:
    out: set[date] = set()
    for m in _DATE.finditer(unicodedata.normalize("NFC", text)):
        g = m.groups()
        d, mo, y = g[0:3] if g[0] else (g[5], g[4], g[3]) if g[3] else g[6:9]
        try:
            out.add(date(int(y), int(mo), int(d)))
        except ValueError:
            continue
    return out


def periods_correct(answer: str, gold_answer: str) -> bool | None:
    """Group C: every change date is stated, and the amounts follow the gold
    periods in order (first mentions; a later recap repeats them)."""
    parts = _PERIOD.split(unicodedata.normalize("NFC", gold_answer))
    starts = [date.fromisoformat(d) for d in parts[1::2]]
    if len(starts) < 2:
        return None
    gold = [x for body in parts[2::2] for x in parse_amounts(body).ordered]
    got = parse_amounts(answer).ordered
    kinds = dict.fromkeys(k for k, _ in gold)

    def seq(items: Sequence[tuple[str, int]], kind: str) -> list[int]:
        return list(dict.fromkeys(v for k, v in items if k == kind))

    return set(starts[1:]) <= stated_dates(answer) and all(
        seq(got, k) == seq(gold, k) for k in kinds
    )


def is_refusal(text: str) -> bool:
    return REFUSAL.lower() in unicodedata.normalize("NFC", text).lower()


def refusal_pr(
    pairs: Sequence[tuple[bool, bool]],
) -> tuple[float | None, float | None]:
    tp = sum(p and s for p, s in pairs)
    predicted = sum(p for p, _ in pairs)
    should = sum(s for _, s in pairs)
    return (tp / predicted if predicted else None, tp / should if should else None)


class _ScoreMetric(BaseMetric):
    """Deterministic metric; a None score means not applicable (skipped)."""

    def __init__(self) -> None:
        self.threshold = 1.0

    def _score(self, tc: LLMTestCase) -> float | None:
        raise NotImplementedError

    def measure(self, test_case: LLMTestCase, *args: Any, **kwargs: Any) -> float:
        score = self._score(test_case)
        self.score, self.skipped = score, score is None
        self.success = score is not None and score >= 1.0
        return score or 0.0

    async def a_measure(
        self, test_case: LLMTestCase, *args: Any, **kwargs: Any
    ) -> float:
        return self.measure(test_case)

    @property
    def __name__(self) -> str:  # type: ignore[override]
        return type(self).__qualname__


def _gold_ids(tc: LLMTestCase) -> list[str]:
    return list((tc.metadata or {}).get("gold_provision_ids", []))


class FineAccuracyMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        ok = fine_correct(tc.actual_output or "", tc.expected_output or "")
        return None if ok is None else float(ok)


class PeriodFineAccuracyMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        ok = periods_correct(tc.actual_output or "", tc.expected_output or "")
        return None if ok is None else float(ok)


class CitationPrecisionMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        text = tc.actual_output or ""
        return citation_precision(
            parse_citations(text), _gold_ids(tc), citation_attempts(text)
        )


class CitationRecallMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        return citation_recall(parse_citations(tc.actual_output or ""), _gold_ids(tc))
