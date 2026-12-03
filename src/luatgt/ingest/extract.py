"""Structured violation records from the penalty decrees (SPEC §5.3, plan M5
step 2). Rule-based: a fine Clause's lead gives the fine range of its Points;
additional-penalty provisions ("Thực hiện hành vi quy định tại ... Điều này
bị ...") give suspension, licence points or other penalties to the Points
they name. Every amount is parsed from, so occurs verbatim in, its source.

Usage: uv run python -m luatgt.ingest.extract"""

import json
import re
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path

from luatgt.ingest.consolidate import Provision, Version, parse_targets, provision_id


@dataclass(frozen=True)
class Violation:
    provision_id: str  # the Point, or a Clause with no Points
    document_id: str
    vehicle_type: str | None
    behavior_text: str
    fine_min: int | None  # VND; None for "Phạt cảnh cáo"
    fine_max: int | None
    suspension_min_months: int | None
    suspension_max_months: int | None
    points_deducted: int | None
    other_penalties: tuple[str, ...]
    source_ids: tuple[str, ...]
    valid_from: date
    valid_to: date | None  # exclusive; None = still valid


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# official typos seen: "từ từ 1.000.000", no "từ", no "đồng" after the minimum
_FINE = re.compile(
    r"phạt tiền (?:từ\s+)*([\d.]+)(?: đồng)? đến ([\d.]+)(?: đồng)?", re.IGNORECASE
)
_WARNING = re.compile(r"phạt cảnh cáo", re.IGNORECASE)
# "giấy phép lái xe (khi điều khiển máy kéo), chứng chỉ ... từ 02 tháng đến 04 tháng"
_SUSPENSION = re.compile(
    r"tước quyền sử dụng giấy phép lái xe[^;.]{0,200}?từ (\d+) tháng đến (\d+) tháng",
    re.IGNORECASE,
)
_POINTS = re.compile(r"trừ điểm giấy phép lái xe (\d+) điểm", re.IGNORECASE)
_VEHICLES = (
    ("xe ô tô", "car"),
    ("xe mô tô", "motorbike"),
    ("xe gắn máy", "motorbike"),
    ("máy kéo", "tractor"),
    ("xe máy chuyên dùng", "tractor"),
    ("xe đạp", "bicycle"),
    ("người đi bộ", "pedestrian"),
)


def fine_range(text: str) -> tuple[int, int] | None:
    m = _FINE.search(_nfc(text))
    if m is None:
        return None
    return int(m[1].replace(".", "")), int(m[2].replace(".", ""))


def suspension_range(text: str) -> tuple[int, int] | None:
    """The one suspension range in `text`; None when there is none or several
    (those name conditions, e.g. "mà gây tai nạn", the rules cannot split)."""
    found = _SUSPENSION.findall(_nfc(text))
    if len(found) != 1:
        return None
    return int(found[0][0]), int(found[0][1])


def points(text: str) -> int | None:
    m = _POINTS.search(_nfc(text))
    return int(m[1]) if m else None


def vehicle_type(article_title: str) -> str | None:
    title = _nfc(article_title).lower()
    hits = [(title.find(k), v) for k, v in _VEHICLES if k in title]
    return min(hits)[1] if hits else None


def _is_fine_lead(text: str) -> bool:
    lead = _nfc(text).lstrip().lower()
    return lead.startswith(("phạt tiền", "phạt cảnh cáo"))


def _at(versions: Sequence[Version], day: date) -> Version | None:
    for v in versions:
        if v.valid_from <= day and (v.valid_to is None or day < v.valid_to):
            return v
    return None


@dataclass
class _Draft:
    behavior: str
    fine: tuple[int, int] | None
    sources: frozenset[str]
    suspension: tuple[int, int] | None = None
    points: int | None = None
    others: tuple[str, ...] = ()


def _drafts_at(
    article: Provision,
    children: dict[str | None, list[Provision]],
    vers: dict[str, list[Version]],
    day: date,
    problems: dict[str, None],
) -> dict[str, _Draft]:
    """Drafts for the Article's fine leaves as the text stands on `day`."""
    art = _at(vers.get(article.id, []), day)
    if art is None or not _nfc(art.heading).lstrip().startswith("Xử phạt"):
        return {}
    drafts: dict[str, _Draft] = {}
    # candidate additional penalties: (provision, its text, text shown as a penalty)
    extra: list[tuple[Provision, str, str]] = []
    for clause in children.get(article.id, []):
        cv = _at(vers.get(clause.id, []), day)
        if cv is None:
            continue
        pts = [
            (p, pv.content)
            for p in children.get(clause.id, [])
            if (pv := _at(vers.get(p.id, []), day)) is not None
        ]
        if not _is_fine_lead(cv.content):
            # a Point keeps its Clause lead: "Tịch thu phương tiện đối với ...: Tái phạm ..."
            extra += [(clause, cv.content, cv.content)]
            extra += [(p, text, f"{cv.content} {text}") for p, text in pts]
            continue
        warning = _WARNING.match(_nfc(cv.content).lstrip()) is not None
        fine = None if warning else fine_range(cv.content)
        for unit, text in pts or [(clause, cv.content)]:
            if fine is None and not warning:
                problems[unit.id] = None
                continue
            drafts[unit.id] = _Draft(text, fine, frozenset({unit.id, clause.id}))
    for prov, text, shown in extra:
        if "quy định tại" not in text:
            continue
        targets, _ = parse_targets(text, article.article)
        ids = [
            provision_id(article.document_id, a, c, p)
            for a, c, p in targets
            if a == article.article
        ]
        hit = [
            leaf
            for leaf in drafts
            if any(leaf == t or leaf.startswith(t + ".") for t in ids)
        ]
        if not hit:
            continue
        flat = _nfc(text)
        if "gây tai nạn" in flat or len(_SUSPENSION.findall(flat)) > 1:
            problems[prov.id] = None  # conditional or several ranges: manual review
            continue
        susp, pts_ = suspension_range(text), points(text)
        for leaf in hit:
            d = drafts[leaf]
            d.sources |= {prov.id}
            if susp is None and pts_ is None:
                d.others += (shown,)
            if susp is not None:
                if d.suspension not in (None, susp):
                    problems[prov.id] = None
                d.suspension = susp
            if pts_ is not None:
                d.points = pts_
    return drafts


def _same(a: Violation, b: Violation) -> bool:
    return replace(a, valid_from=b.valid_from, valid_to=b.valid_to) == b


def extract_document(
    document_id: str, provisions: Sequence[Provision], versions: Sequence[Version]
) -> tuple[list[Violation], list[str]]:
    """Records over maximal intervals with constant fields, in reading order,
    and the ids of provisions that need manual review."""
    vers: dict[str, list[Version]] = {}
    for v in versions:
        vers.setdefault(v.provision_id, []).append(v)
    children: dict[str | None, list[Provision]] = {}
    for p in provisions:
        children.setdefault(p.parent_id, []).append(p)
    problems: dict[str, None] = {}  # ordered set
    out: list[Violation] = []
    for article in children.get(None, []):
        members = [article]
        for c in children.get(article.id, []):
            members += [c, *children.get(c.id, [])]
        mv = [v for m in members for v in vers.get(m.id, [])]
        bounds = sorted(
            {v.valid_from for v in mv} | {v.valid_to for v in mv if v.valid_to}
        )
        last: dict[str, int] = {}  # leaf -> index in `out` of its latest record
        for i, day in enumerate(bounds):
            end = bounds[i + 1] if i + 1 < len(bounds) else None
            av = _at(vers.get(article.id, []), day)
            vtype = vehicle_type(f"{av.heading} {av.content}") if av else None
            for leaf, d in _drafts_at(article, children, vers, day, problems).items():
                rec = Violation(
                    leaf,
                    document_id,
                    vtype,
                    d.behavior,
                    d.fine[0] if d.fine else None,
                    d.fine[1] if d.fine else None,
                    d.suspension[0] if d.suspension else None,
                    d.suspension[1] if d.suspension else None,
                    d.points,
                    d.others,
                    tuple(sorted(d.sources)),
                    day,
                    end,
                )
                j = last.get(leaf)
                if j is not None and out[j].valid_to == day and _same(out[j], rec):
                    out[j] = replace(out[j], valid_to=end)
                else:
                    last[leaf] = len(out)
                    out.append(rec)
    order = {p.id: i for i, p in enumerate(provisions)}
    out.sort(key=lambda r: (order.get(r.provision_id, -1), r.valid_from))
    return out, list(problems)


def _load(path: Path) -> tuple[str, list[Provision], list[Version]]:
    d = json.loads(path.read_text(encoding="utf-8"))
    versions = [
        Version(
            v["provision_id"],
            v["heading"],
            v["content"],
            date.fromisoformat(v["valid_from"]),
            date.fromisoformat(v["valid_to"]) if v["valid_to"] else None,
            v["amended_by"],
        )
        for v in d["versions"]
    ]
    return d["document_id"], [Provision(**p) for p in d["provisions"]], versions


def main(
    folder: Path = Path("data/processed/consolidated"),
    out: Path = Path("data/processed/violations.jsonl"),
    reports: Path = Path("data/reports"),
) -> int:
    records: list[Violation] = []
    report: dict[str, dict[str, object]] = {}
    for path in sorted(folder.glob("*.json")):
        doc_id, provisions, versions = _load(path)
        recs, problems = extract_document(doc_id, provisions, versions)
        if not recs and not problems:
            continue
        records += recs
        report[doc_id] = {
            "records": len(recs),
            "leaves": len({r.provision_id for r in recs}),
            "warning_only": sum(r.fine_min is None for r in recs),
            "with_suspension": sum(r.suspension_min_months is not None for r in recs),
            "with_points": sum(r.points_deducted is not None for r in recs),
            "with_other": sum(bool(r.other_penalties) for r in recs),
            "problems": problems,
        }
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(asdict(r), ensure_ascii=False, default=str) + "\n")
    reports.mkdir(parents=True, exist_ok=True)
    name = reports / f"violations_{date.today():%Y-%m-%d}.json"
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    name.write_text(text, encoding="utf-8")
    summary = {k: {**v, "problems": len(v["problems"])} for k, v in report.items()}  # type: ignore[arg-type]
    sys.stdout.buffer.write(
        (json.dumps(summary, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    )
    print(f"{len(records)} records -> {out}; report -> {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
