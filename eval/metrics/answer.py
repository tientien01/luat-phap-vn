"""Answer metrics: citations, Fine Accuracy, refusal (SPEC §11.4, §11.5)."""

import os
import re
import unicodedata
from collections.abc import Collection, Sequence
from datetime import date, timedelta
from typing import Any

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

from luatgt.generation.citations import (
    REFUSAL,
    citation_attempts,
    parse_citations,
)
from luatgt.generation.numbers import parse_amounts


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


def _dates_before_first_amount(answer: str) -> set[date]:
    for m in re.finditer(r"\s|$", answer):
        if parse_amounts(answer[: m.start()]).ordered:
            return stated_dates(answer[: m.start()])
    return stated_dates(answer)


def periods_correct(answer: str, gold_answer: str) -> bool | None:
    """Group C: every change date is stated (or the day before it, "đến hết
    31/12/2024"), and the amounts follow the gold periods in chronological or
    reverse order (first mentions; a later recap repeats them). Periods older
    than the gold's first are allowed when the answer dates them (M7 #9)."""
    parts = _PERIOD.split(unicodedata.normalize("NFC", gold_answer))
    starts = [date.fromisoformat(d) for d in parts[1::2]]
    if len(starts) < 2:
        return None
    bodies = [parse_amounts(body).ordered for body in parts[2::2]]
    forward = [x for b in bodies for x in b]
    backward = [x for b in reversed(bodies) for x in b]
    got = parse_amounts(answer).ordered
    stated = stated_dates(answer)
    older = any(d < starts[0] for d in stated)
    # today first: no older date before the first amount, else a swap
    newest_first = all(d >= starts[-1] for d in _dates_before_first_amount(answer))

    def seq(items: Sequence[tuple[str, int]], kind: str) -> list[int]:
        return list(dict.fromkeys(v for k, v in items if k == kind))

    def ok(kind: str) -> bool:
        a, fwd, back = seq(got, kind), seq(forward, kind), seq(backward, kind)
        if a == fwd or (newest_first and a == back):
            return True
        # periods older than the gold's: before it in time, after it backward
        return older and (
            a[-len(fwd) :] == fwd or (newest_first and a[: len(back)] == back)
        )

    return all(
        s in stated or s - timedelta(days=1) in stated for s in starts[1:]
    ) and all(ok(k) for k in dict.fromkeys(k for k, _ in forward))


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
