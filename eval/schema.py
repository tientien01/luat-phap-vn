"""Evaluation dataset schema: one Sample per JSONL line (plan M3, Interfaces)."""

import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path
from typing import Any

GROUPS = ("A", "B", "C", "D", "E")
SPLITS = ("dev", "test")
STYLES = ("legal", "colloquial")

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ENUMS = {"category": GROUPS, "split": SPLITS, "style": STYLES}


class DatasetError(ValueError):
    """The dataset is malformed; the message starts with `path:line`."""


@dataclass(frozen=True)
class Sample:
    id: str
    question: str
    as_of: date
    gold_provision_ids: tuple[str, ...]
    gold_answer: str
    category: str
    vehicle_type: str | None
    split: str
    style: str


_FIELDS = [f.name for f in fields(Sample)]


def _sample(row: Any, where: str) -> Sample:
    if not isinstance(row, dict):
        raise DatasetError(f"{where}: expected a JSON object")
    missing = [k for k in _FIELDS if k not in row]
    unknown = [k for k in row if k not in _FIELDS]
    if missing or unknown:
        raise DatasetError(f"{where}: missing {missing}, unknown {unknown}")
    for key in ("id", "question", "as_of", "gold_answer", *_ENUMS):
        if not isinstance(row[key], str):
            raise DatasetError(f"{where}: {key} must be a string")
    ids = row["gold_provision_ids"]
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise DatasetError(f"{where}: gold_provision_ids must be a list of strings")
    if row["vehicle_type"] is not None and not isinstance(row["vehicle_type"], str):
        raise DatasetError(f"{where}: vehicle_type must be a string or null")
    for key, allowed in _ENUMS.items():
        if row[key] not in allowed:
            raise DatasetError(f"{where}: {key} must be one of {allowed}")
    try:
        if not _ISO_DATE.fullmatch(row["as_of"]):
            raise ValueError
        as_of = date.fromisoformat(row["as_of"])
    except ValueError:
        raise DatasetError(f"{where}: as_of must be a YYYY-MM-DD date") from None
    if not row["id"] or not row["question"]:
        raise DatasetError(f"{where}: id and question must be non-empty")
    if not ids and row["category"] != "E":
        raise DatasetError(f"{where}: gold_provision_ids empty outside group E")
    return Sample(**{**row, "as_of": as_of, "gold_provision_ids": tuple(ids)})


def load_samples(path: Path) -> list[Sample]:
    """Parse a JSONL dataset; raise DatasetError naming `path:line`."""
    samples: list[Sample] = []
    seen: set[str] = set()
    lines = path.read_text(encoding="utf-8").splitlines()
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        where = f"{path}:{lineno}"
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            raise DatasetError(f"{where}: invalid JSON ({e})") from e
        sample = _sample(row, where)
        if sample.id in seen:
            raise DatasetError(f"{where}: duplicate id {sample.id}")
        seen.add(sample.id)
        samples.append(sample)
    return samples


def dump_samples(samples: Sequence[Sample], path: Path) -> None:
    """Write samples as UTF-8 JSONL with LF line ends."""
    lines = [
        json.dumps({**asdict(s), "as_of": s.as_of.isoformat()}, ensure_ascii=False)
        for s in samples
    ]
    path.write_text(
        "".join(line + "\n" for line in lines), encoding="utf-8", newline="\n"
    )
