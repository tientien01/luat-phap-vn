"""Baselines B0 (closed-book) and B1 (naive RAG) of SPEC §11.3, plan M3 step 8."""

from dataclasses import dataclass
from datetime import date
from typing import Protocol

from eval.schema import Sample


@dataclass(frozen=True)
class Passage:
    """A retrievable chunk and the provisions it holds text of."""

    text: str
    document_id: str
    provision_ids: tuple[str, ...]
    valid_from: date | None = None  # E chunks: one version interval;
    valid_to: date | None = None  # B1 enacted-text chunks have none


@dataclass(frozen=True)
class Answer:
    text: str
    retrieved: tuple[Passage, ...]  # ranked; empty for B0


class Answerer(Protocol):
    name: str

    def answer(self, sample: Sample, current: date) -> Answer: ...
