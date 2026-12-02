"""Answer metrics: citations, Fine Accuracy, refusal (SPEC §11.4, §11.5)."""

import os
import re
import unicodedata
from collections.abc import Collection, Sequence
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
    rf"(?:khoản\s+(\d+){_SEP})?điều\s+(\d+){_SEP}(?:của\s+)?"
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


def citation_matches(pred: str, gold: str) -> bool:
    return pred == gold or pred.startswith(gold + ".")


def citation_precision(pred: Sequence[str], gold: Collection[str]) -> float | None:
    if not pred:
        return None
    return sum(any(citation_matches(p, g) for g in gold) for p in pred) / len(pred)


def citation_recall(pred: Sequence[str], gold: Collection[str]) -> float | None:
    if not gold:
        return None
    return sum(any(citation_matches(p, g) for p in pred) for g in gold) / len(gold)


def fine_correct(answer: str, gold_answer: str) -> bool | None:
    a, g = parse_amounts(answer), parse_amounts(gold_answer)
    kinds = [(g.vnd, a.vnd), (g.months, a.months), (g.points, a.points)]
    checked = [want == got for want, got in kinds if want]
    return all(checked) if checked else None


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


class CitationPrecisionMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        return citation_precision(
            parse_citations(tc.actual_output or ""), _gold_ids(tc)
        )


class CitationRecallMetric(_ScoreMetric):
    def _score(self, tc: LLMTestCase) -> float | None:
        return citation_recall(parse_citations(tc.actual_output or ""), _gold_ids(tc))
