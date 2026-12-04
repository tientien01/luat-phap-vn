"""Answer generation (SPEC §7.2 steps 5–6)."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Passage:
    """A retrievable chunk and the provisions it holds text of."""

    text: str
    document_id: str
    provision_ids: tuple[str, ...]
    valid_from: date | None = None  # E chunks: one version interval;
    valid_to: date | None = None  # B1 enacted-text chunks have none
