"""Evaluation dataset schema: one Sample per JSONL line (plan M3, Interfaces).

Group F (SPEC §11.6) adds `gold_rows` and `gold_total`; both keys are optional
in the JSON (absent = None), required in group F and forbidden elsewhere.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path
from typing import Any

from eval.gold_total import GoldRow, GoldTotal, compute_total, gold_answer

GROUPS = ("A", "B", "C", "D", "E", "F")
SPLITS = ("dev", "test")
STYLES = ("legal", "colloquial")
F_ROWS = (2, 4)  # rows per group F sample, inclusive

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
    gold_rows: tuple[GoldRow, ...] | None = None
    gold_total: GoldTotal | None = None


_OPTIONAL = ("gold_rows", "gold_total")
_FIELDS = [f.name for f in fields(Sample)]
_REQUIRED = [k for k in _FIELDS if k not in _OPTIONAL]
_ROW_KEYS = [f.name for f in fields(GoldRow)]
_TOTAL_KEYS = [f.name for f in fields(GoldTotal)]


def _int(value: Any, nullable: bool) -> bool:
    if value is None:
        return nullable
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _record(obj: Any, keys: Sequence[str], ints: Sequence[str], where: str) -> None:
    """`obj` is a JSON object with exactly `keys`; `ints` non-negative int, the
    rest non-negative int|null except `provision_id` (a string)."""
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise DatasetError(f"{where}: expected an object with keys {list(keys)}")
    for key in keys:
        value = obj[key]
        if key == "provision_id":
            ok = isinstance(value, str) and bool(value)
        else:
            ok = _int(value, nullable=key not in ints)
        if not ok:
            raise DatasetError(f"{where}: bad {key} {value!r}")


def _gold(
    row: dict[str, Any], where: str
) -> tuple[tuple[GoldRow, ...] | None, GoldTotal | None]:
    rows: tuple[GoldRow, ...] | None = None
    total: GoldTotal | None = None
    if "gold_rows" in row:
        raw = row["gold_rows"]
        if not isinstance(raw, list):
            raise DatasetError(f"{where}: gold_rows must be a list")
        for i, r in enumerate(raw, 1):
            _record(r, _ROW_KEYS, ("fine_min", "fine_max"), f"{where}: gold_rows[{i}]")
            low, high = r["suspension_min_months"], r["suspension_max_months"]
            if (low is None) != (high is None) or (
                low is not None and not 0 < low <= high
            ):
                raise DatasetError(
                    f"{where}: gold_rows[{i}]: suspension months must be both "
                    f"null or 0 < min <= max, got {low}, {high}"
                )
        rows = tuple(GoldRow(**r) for r in raw)
    if "gold_total" in row:
        raw = row["gold_total"]
        _record(raw, _TOTAL_KEYS, ("fine_min", "fine_max"), f"{where}: gold_total")
        total = GoldTotal(**raw)
    return rows, total


def _check_f(s: Sample, where: str) -> None:
    if s.category != "F":
        if s.gold_rows is not None or s.gold_total is not None:
            raise DatasetError(f"{where}: gold_rows/gold_total outside group F")
        return
    if s.gold_rows is None or s.gold_total is None:
        raise DatasetError(f"{where}: group F needs gold_rows and gold_total")
    ids = tuple(r.provision_id for r in s.gold_rows)
    if not F_ROWS[0] <= len(ids) <= F_ROWS[1]:
        raise DatasetError(f"{where}: group F has {len(ids)} gold rows, want 2–4")
    if len(set(ids)) != len(ids):
        raise DatasetError(f"{where}: group F gold rows repeat a provision id")
    if ids != s.gold_provision_ids:
        raise DatasetError(f"{where}: gold_provision_ids differ from gold_rows ids")
    try:
        want = compute_total(s.gold_rows, s.as_of)
    except ValueError as e:
        raise DatasetError(f"{where}: {e}") from None
    if s.gold_total != want:
        raise DatasetError(f"{where}: gold_total {s.gold_total} != computed {want}")
    if s.gold_answer != gold_answer(s.gold_rows, want):
        raise DatasetError(f"{where}: gold_answer differs from the computed one")


def _sample(row: Any, where: str) -> Sample:
    if not isinstance(row, dict):
        raise DatasetError(f"{where}: expected a JSON object")
    missing = [k for k in _REQUIRED if k not in row]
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
    rows, total = _gold(row, where)
    sample = Sample(
        **{
            **row,
            "as_of": as_of,
            "gold_provision_ids": tuple(ids),
            "gold_rows": rows,
            "gold_total": total,
        }
    )
    _check_f(sample, where)
    return sample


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


def sample_json(s: Sample) -> dict[str, Any]:
    """The JSON object of `s`; `gold_rows`/`gold_total` only when set."""
    out = {**asdict(s), "as_of": s.as_of.isoformat()}
    for key in _OPTIONAL:
        if out[key] is None:
            del out[key]
    return out


def dump_samples(samples: Sequence[Sample], path: Path) -> None:
    """Write samples as UTF-8 JSONL with LF line ends."""
    lines = [json.dumps(sample_json(s), ensure_ascii=False) for s in samples]
    path.write_text(
        "".join(line + "\n" for line in lines), encoding="utf-8", newline="\n"
    )
