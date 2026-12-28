"""Who a violation record applies to, when its Article names no one vehicle
(plan realistic-questions). "Không có giấy phép lái xe" is worded the same in
Decree 168/2024 Art. 18 for small motorbikes, large ones and cars: only the lead of
its Clause tells them apart. The indexed chunk holds that lead, so records are
completed when they are loaded, without a change to the stored data."""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import replace

from luatgt.ingest.extract import _VEHICLES, Violation
from luatgt.ingest.index import Chunk

_LEAD = re.compile(
    r"đối với (người điều khiển [^:]+?),? (?:thực hiện|vi phạm|có) một trong",
    re.IGNORECASE,
)
_OWN = re.compile(
    r"\s*(?:phạt [^.]*?đối với )?(người điều khiển [^;:]+)", re.IGNORECASE
)
# the rider's vehicle ends where the act starts
_ACT = re.compile(r"\s(?:không|có|sử dụng|thực hiện|kinh doanh)\s", re.IGNORECASE)


def subject(text: str) -> str | None:
    """The person a Clause's lead names: "người điều khiển xe mô tô ..."."""
    m = _LEAD.search(unicodedata.normalize("NFC", text))
    return m[1].strip() if m else None


def subject_vehicle(text: str) -> str | None:
    """The one vehicle type `text` names; None for none or several."""
    low = unicodedata.normalize("NFC", text).lower()
    found = {v for k, v in _VEHICLES if k in low}
    return found.pop() if len(found) == 1 else None


def with_subjects(
    records: Sequence[Violation], chunks: Sequence[Chunk]
) -> list[Violation]:
    """`records` with `applies_to` and the vehicle type of those that had none."""
    texts: dict[str, list[Chunk]] = {}
    for c in chunks:
        if len(c.provision_ids) == 1:
            texts.setdefault(c.provision_ids[0], []).append(c)
    out = []
    for r in records:
        if r.vehicle_type is None:
            lead = next(
                (
                    s
                    for c in texts.get(r.provision_id, [])
                    if c.valid_from <= r.valid_from
                    and (c.valid_to is None or r.valid_from < c.valid_to)
                    and (s := subject(c.text))
                ),
                None,
            )
            named = lead
            if named is None and (own := _OWN.match(r.behavior_text)):
                named = _ACT.split(own[1], maxsplit=1)[0]
            if named and (vehicle := subject_vehicle(named)):
                r = replace(r, vehicle_type=vehicle, applies_to=lead)
            elif lead:
                r = replace(r, applies_to=lead)
        out.append(r)
    return out
