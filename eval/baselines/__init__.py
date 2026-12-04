"""Baselines B0 (closed-book) and B1 (naive RAG) of SPEC §11.3, plan M3 step 8."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol

from eval.schema import Sample
from luatgt.generation import Passage

__all__ = ["Answer", "Answerer", "Passage"]


@dataclass(frozen=True)
class Answer:
    text: str
    retrieved: tuple[Passage, ...]  # ranked; empty for B0
    # per-answer facts for the run record (E6+: intent, top score, retries ...)
    info: Mapping[str, object] = field(default_factory=dict)


class Answerer(Protocol):
    name: str

    def answer(self, sample: Sample, current: date) -> Answer: ...
