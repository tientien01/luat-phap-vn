"""Structured violation records from the penalty decrees (SPEC §5.3, plan M5
step 2). Rule-based: a fine Clause's lead gives the fine range of its Points;
additional-penalty provisions ("Thực hiện hành vi quy định tại ... Điều này
bị ...") give suspension, licence points or other penalties to the Points
they name. Every amount is parsed from, so occurs verbatim in, its source.
Conditional suspensions or points ("gây tai nạn", "trường hợp", "tái phạm")
go to manual review instead of a record; the condition holds back only its own
sentence, its own "; " rule ("...; tái phạm ... quy định tại ... bị ..."), or
its own "; " reference group when it sits in parentheses. A "(trừ ...)"
exception before the suspension or points is no condition on them.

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
    vehicle_type: str | None  # None: the Article names no driver's vehicle
    behavior_text: str
    fine_min: int | None  # VND, for an individual; None for "Phạt cảnh cáo"
    fine_max: int | None
    suspension_min_months: int | None
    suspension_max_months: int | None
    points_deducted: int | None
    other_penalties: tuple[str, ...]
    source_ids: tuple[str, ...]
    valid_from: date
    valid_to: date | None  # exclusive; None = still valid
    org_fine_min: int | None = None  # "..., từ X đồng đến Y đồng đối với tổ chức"
    org_fine_max: int | None = None
    # the person the Clause's lead names, filled at load (`ingest/subject.py`)
    applies_to: str | None = None


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# official typos seen: "từ từ 1.000.000", no "từ", no "đồng" after the minimum
_RANGE = r"(?:từ\s+)*([\d.]+)(?: đồng)? đến ([\d.]+)(?: đồng)?"
_FINE = re.compile(rf"phạt tiền {_RANGE}", re.IGNORECASE)
_ORG = re.compile(rf"đối với cá nhân,\s*{_RANGE} đối với tổ chức", re.IGNORECASE)
# a lead whose only subject is an organization: no individual's fine
_ORG_ONLY = re.compile(
    rf"\s*phạt tiền {_RANGE}\s+đối với\s+(?:các\s+)?"
    r"(?:tổ chức|doanh nghiệp|cơ sở|đơn vị|trung tâm)",
    re.IGNORECASE,
)
_WARNING = re.compile(r"phạt cảnh cáo", re.IGNORECASE)
# "giấy phép lái xe (khi điều khiển máy kéo), chứng chỉ ... từ 02 tháng đến 04 tháng"
_SUSPENSION = re.compile(
    r"tước quyền sử dụng giấy phép lái xe[^;.]{0,200}?từ (\d+) tháng đến (\d+) tháng",
    re.IGNORECASE,
)
# "trừ điểm giấy phép lái xe (khi điều khiển xe ô tô) 02 điểm" (168/2024 D21)
_POINTS = re.compile(
    r"trừ điểm giấy phép lái xe (?:\(khi điều khiển ([^)]*)\) )?(\d+) điểm",
    re.IGNORECASE,
)
_CONDITION = re.compile(r"gây tai nạn|trường hợp|tái phạm", re.IGNORECASE)
_PAREN_CONDITION = re.compile(rf"\([^)]*(?:{_CONDITION.pattern})[^)]*\)", re.IGNORECASE)
# "bị tịch thu phương tiện (trừ trường hợp xe ô tô ...) và bị tước ...":
# an exception to an earlier penalty, not a condition on the suspension
_EXCEPTION = re.compile(r"\(\s*trừ\b[^)]*\)", re.IGNORECASE)
_REFERS = re.compile(r"quy định tại", re.IGNORECASE)
_UNIT = re.compile(r"\b(?:điều|khoản|điểm)\b", re.IGNORECASE)
# "...; tái phạm ... hành vi quy định tại ... bị ...": a "; " part that
# starts its own rule, as opposed to a reference group ("; Khoản 9 Điều này")
_RULE_SPLIT = re.compile(r";\s+")
# a sentence ends at ". " before any capital, accented ones included
_SENTENCE = re.compile(r"(?<=\.)\s+(?=[^\W\d_])")
_OTHER = re.compile(r"tịch thu|buộc", re.IGNORECASE)
_VERB = re.compile(r"\s(?:thì\s+)?(?:còn\s+)?(?:bị|buộc)\s", re.IGNORECASE)
_EXTERNAL = re.compile(r"nghị định|luật|thông tư", re.IGNORECASE)
_DRIVER_TITLE = re.compile(
    r"xử phạt(?:, trừ điểm giấy phép lái(?: xe)?)?(?: của)? người "
    r"(?:điều khiển|đi bộ)",
    re.IGNORECASE,
)
_RAIL = re.compile(r"đường sắt|\btàu\b", re.IGNORECASE)
_VEHICLES = (
    ("xe ô tô", "car"),
    ("xe mô tô", "motorbike"),
    ("xe gắn máy", "motorbike"),
    ("máy kéo", "tractor"),
    ("xe máy chuyên dùng", "tractor"),
    ("xe đạp", "bicycle"),
    ("người đi bộ", "pedestrian"),
)
VEHICLE_TYPES = frozenset(v for _, v in _VEHICLES)


def _int(s: str) -> int:
    return int(s.replace(".", ""))


def fine_range(text: str) -> tuple[int, int] | None:
    m = _FINE.search(_nfc(text))
    return (_int(m[1]), _int(m[2])) if m else None


def org_fine_range(text: str) -> tuple[int, int] | None:
    m = _ORG.search(_nfc(text))
    return (_int(m[1]), _int(m[2])) if m else None


def suspension_range(text: str) -> tuple[int, int] | None:
    """The one suspension range in `text`; None when there is none or several
    (those name conditions, e.g. "mà gây tai nạn", the rules cannot split)."""
    found = _SUSPENSION.findall(_nfc(text))
    if len(found) != 1:
        return None
    return int(found[0][0]), int(found[0][1])


def points(text: str) -> int | None:
    m = _POINTS.search(_nfc(text))
    return int(m[2]) if m else None


def _points_vehicle(text: str) -> str | None:
    """The vehicle a points deduction is limited to, as in "(khi điều khiển xe ô
    tô)"; None when unlimited."""
    m = _POINTS.search(_nfc(text))
    return m[1] if m else None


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
    lead: str  # the text holding the fine
    sources: frozenset[str]
    suspension: tuple[int, int] | None = None
    points: int | None = None
    others: tuple[str, ...] = ()


def _starts_rule(part: str) -> bool:
    """Whether a "; " part is a rule of its own: it refers ("quy định tại")
    and names no unit before doing so, and a penalty verb follows."""
    m = _REFERS.search(part)
    return (
        m is not None
        and not _UNIT.search(part[: m.start()])
        and _VERB.search(part, m.end()) is not None
    )


def _rules(sentence: str) -> list[str]:
    """`sentence` split into the rules it joins with "; ", e.g. a penalty and
    its "tái phạm" aggravation, so a condition holds back only its own rule."""
    parts = _RULE_SPLIT.split(sentence)
    out = [parts[0]]
    for part in parts[1:]:
        if _starts_rule(part):
            out[-1] += ";"
            out.append(part)
        else:
            out[-1] += "; " + part
    return out


def _unconditional(text: str) -> str:
    """`text` without "(trừ ...)" exceptions that precede its suspension or
    points; what is left decides whether the penalty is conditional."""
    m = _SUSPENSION.search(text) or _POINTS.search(text)
    end = m.start() if m else len(text)
    return _EXCEPTION.sub("", text[:end]) + text[end:]


def _drop_conditional_groups(text: str) -> tuple[str, bool]:
    """`text` without the "; " reference groups a parenthesized condition
    qualifies ("Khoản 4 (trường hợp vượt ...); Điểm c Khoản 3 Điều này bị
    ..."), and whether any was dropped. The last group, which names the
    Article, is never dropped: such a text stays whole (manual review)."""
    refers = _REFERS.search(text)
    if refers is None:
        return text, False
    start = refers.end()
    verb = _VERB.search(text, start)
    end = verb.start() if verb else len(text)
    segment = text[start:end]
    core = segment.rstrip("; ")  # "... Điều này (trường hợp ...);" has no empty group
    groups = core.split(";")
    if _PAREN_CONDITION.search(groups[-1]) or not any(
        _PAREN_CONDITION.search(g) for g in groups
    ):
        return text, False
    kept = [g for g in groups if not _PAREN_CONDITION.search(g)]
    return text[:start] + ";".join(kept) + segment[len(core) :] + text[end:], True


def _targets(article: Provision, text: str) -> list[str]:
    """Same-Article ids named after "quy định tại", up to the penalty verb;
    none when the reference leaves the Article's document."""
    refers = _REFERS.search(_nfc(text))
    if refers is None:
        return []
    segment = _nfc(text)[refers.start() :]
    if (verb := _VERB.search(segment)) is not None:
        segment = segment[: verb.start()]
    if _EXTERNAL.search(segment):
        return []
    targets, _ = parse_targets(segment, article.article)
    return [
        provision_id(article.document_id, a, c, p)
        for a, c, p in targets
        if a == article.article
    ]


@dataclass
class _Problems:
    leaves: dict[str, None]  # fine leaves with no parseable fine (ordered sets)
    extra: dict[str, None]  # additional penalties left to manual review


def _drafts_at(
    article: Provision,
    children: dict[str | None, list[Provision]],
    vers: dict[str, list[Version]],
    day: date,
    problems: _Problems,
    vtype: str | None,
) -> dict[str, _Draft]:
    """Drafts for the Article's fine leaves as the text stands on `day`."""
    drafts: dict[str, _Draft] = {}
    extra: list[tuple[Provision, str, str]] = []  # (provision, text, text shown)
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
            extra.append((clause, cv.content, cv.content))
            for p, text in pts:
                if _is_fine_lead(text):  # "Xử phạt như sau: a) Phạt tiền từ ..."
                    drafts[p.id] = _Draft(text, text, frozenset({p.id}))
                else:  # keeps its lead: "Tịch thu phương tiện đối với ...: Tái phạm ..."
                    extra.append((p, text, f"{cv.content} {text}"))
            continue
        # a Clause with Points never stands for them, even once they expire
        leaves = pts if children.get(clause.id) else [(clause, cv.content)]
        for unit, text in leaves:
            drafts[unit.id] = _Draft(text, cv.content, frozenset({unit.id, clause.id}))
    for prov, whole, whole_shown in extra:
        parts = _SENTENCE.split(_nfc(whole))
        # split only before capitals; "... 1. bị ..." stays one sentence
        sentences = parts if all(t[0].isupper() for t in parts) else [_nfc(whole)]
        sentences = [r for s in sentences for r in _rules(s)]
        if not any(_hit(drafts, _targets(article, t)) for t in sentences):
            continue  # names none of this Article's fine leaves: nothing to review
        lead = _nfc(whole_shown[: len(whole_shown) - len(whole)])  # "" or "<lead> "
        for text in sentences:
            if (
                len(sentences) > 1
                and not _targets(article, text)
                and (
                    _SUSPENSION.search(text)
                    or _POINTS.search(text)
                    or _CONDITION.search(_unconditional(text))
                )
            ):
                problems.extra[prov.id] = None  # its Points are in another sentence
                continue
            # one sentence of several is shown with the lead, without the others
            _apply_extra(article, drafts, prov, text, lead + text, problems, vtype)
    return drafts


def _hit(drafts: dict[str, _Draft], ids: list[str]) -> list[str]:
    return [d for d in drafts if any(d == t or d.startswith(t + ".") for t in ids)]


def _apply_extra(
    article: Provision,
    drafts: dict[str, _Draft],
    prov: Provision,
    text: str,
    shown: str,
    problems: _Problems,
    vtype: str | None,
) -> None:
    """Adds one additional-penalty sentence to the drafts it names."""
    flat, dropped = _drop_conditional_groups(_nfc(text))
    hit = _hit(drafts, _targets(article, flat))
    if dropped:
        problems.extra[prov.id] = None  # the conditional groups: manual review
    if not hit:
        return
    susp, pts_ = suspension_range(flat), points(flat)
    limited = _points_vehicle(flat)
    if limited is not None and (
        vehicle_type(limited) is None or vehicle_type(limited) != vtype
    ):
        pts_ = None  # another vehicle's deduction; the text stays in others
    several = len(_SUSPENSION.findall(flat)) > 1
    if several or ((susp or pts_) and _CONDITION.search(_unconditional(flat))):
        problems.extra[prov.id] = None  # conditional: manual review
        return
    for leaf in hit:
        d = drafts[leaf]
        d.sources |= {prov.id}
        if (susp is None and pts_ is None) or _OTHER.search(flat) or limited:
            d.others += (shown,)
        if susp is not None:
            if d.suspension not in (None, susp):
                problems.extra[prov.id] = None
            d.suspension = susp
        if pts_ is not None:
            if d.points not in (None, pts_):
                problems.extra[prov.id] = None
            d.points = pts_


def _same(a: Violation, b: Violation) -> bool:
    return replace(a, valid_from=b.valid_from, valid_to=b.valid_to) == b


def _texts(ids: Sequence[str], vers: dict[str, list[Version]], day: date) -> list[str]:
    return [v.content if (v := _at(vers.get(i, []), day)) else "" for i in ids]


def _extract(
    document_id: str, provisions: Sequence[Provision], versions: Sequence[Version]
) -> tuple[list[Violation], _Problems]:
    vers: dict[str, list[Version]] = {}
    for v in versions:
        vers.setdefault(v.provision_id, []).append(v)
    children: dict[str | None, list[Provision]] = {}
    for p in provisions:
        children.setdefault(p.parent_id, []).append(p)
    problems = _Problems({}, {})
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
            av = _at(vers.get(article.id, []), day)
            title = _nfc(f"{av.heading} {av.content}") if av else ""
            if not title.lstrip().startswith("Xử phạt") or _RAIL.search(title):
                continue  # not a penalty Article, or rail (SPEC §1.4)
            vtype = vehicle_type(title) if _DRIVER_TITLE.match(title.lstrip()) else None
            end = bounds[i + 1] if i + 1 < len(bounds) else None
            drafts = _drafts_at(article, children, vers, day, problems, vtype)
            for leaf, d in drafts.items():
                warning = _WARNING.match(_nfc(d.lead).lstrip()) is not None
                fine = None if warning else fine_range(d.lead)
                if fine is None and not warning:
                    problems.leaves[leaf] = None
                    continue
                org = None if warning else org_fine_range(d.lead)
                if fine and org is None and _ORG_ONLY.match(_nfc(d.lead)):
                    fine, org = None, fine  # "Phạt tiền ... đối với tổ chức ..."
                rec = Violation(
                    leaf,
                    document_id,
                    vtype,
                    d.behavior,
                    fine[0] if fine else None,
                    fine[1] if fine else None,
                    d.suspension[0] if d.suspension else None,
                    d.suspension[1] if d.suspension else None,
                    d.points,
                    d.others,
                    tuple(sorted(d.sources)),
                    day,
                    end,
                    org[0] if org else None,
                    org[1] if org else None,
                )
                j = last.get(leaf)
                if (
                    j is not None
                    and out[j].valid_to == day
                    and _same(out[j], rec)
                    # an amended source text starts a new record (spot check #19)
                    and _texts(rec.source_ids, vers, bounds[i - 1])
                    == _texts(rec.source_ids, vers, day)
                ):
                    out[j] = replace(out[j], valid_to=end)
                else:
                    last[leaf] = len(out)
                    out.append(rec)
    order = {p.id: i for i, p in enumerate(provisions)}
    out.sort(key=lambda r: (order.get(r.provision_id, -1), r.valid_from))
    return out, problems


def extract_document(
    document_id: str, provisions: Sequence[Provision], versions: Sequence[Version]
) -> tuple[list[Violation], list[str]]:
    """Records over maximal intervals with constant fields, in reading order,
    and the ids of provisions that need manual review."""
    records, problems = _extract(document_id, provisions, versions)
    return records, [*problems.leaves, *problems.extra]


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


def load_violations(
    path: Path = Path("data/processed/violations.jsonl"),
) -> list[Violation]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        d["other_penalties"] = tuple(d["other_penalties"])
        d["source_ids"] = tuple(d["source_ids"])
        d["valid_from"] = date.fromisoformat(d["valid_from"])
        d["valid_to"] = date.fromisoformat(d["valid_to"]) if d["valid_to"] else None
        out.append(Violation(**d))
    return out


def main(
    folder: Path = Path("data/processed/consolidated"),
    out: Path = Path("data/processed/violations.jsonl"),
    reports: Path = Path("data/reports"),
    review: Path = Path("data/manual_review/violations.yaml"),
) -> int:
    import yaml  # ingest group only; the API imports Violation from here

    records: list[Violation] = []
    report: dict[str, dict[str, object]] = {}
    queue: dict[str, list[dict[str, str]]] = {}
    for path in sorted(folder.glob("*.json")):
        doc_id, provisions, versions = _load(path)
        recs, problems = _extract(doc_id, provisions, versions)
        if not recs and not problems.leaves and not problems.extra:
            continue
        records += recs
        leaves = len({r.provision_id for r in recs})
        text = {p.id: p.text for p in provisions}
        report[doc_id] = {
            "records": len(recs),
            "fine_leaves": leaves + len(problems.leaves),
            "fine_coverage": round(leaves / (leaves + len(problems.leaves)), 4),
            "warning_only": sum(r.fine_min is None for r in recs),
            "with_org_fine": sum(r.org_fine_min is not None for r in recs),
            "with_suspension": sum(r.suspension_min_months is not None for r in recs),
            "with_points": sum(r.points_deducted is not None for r in recs),
            "with_other": sum(bool(r.other_penalties) for r in recs),
            "leaf_problems": list(problems.leaves),
            "review_problems": list(problems.extra),
        }
        queue[doc_id] = [
            {"provision_id": pid, "text": text.get(pid, "")}
            for pid in [*problems.leaves, *problems.extra]
        ]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(asdict(r), ensure_ascii=False, default=str) + "\n")
    reports.mkdir(parents=True, exist_ok=True)
    name = reports / f"violations_{date.today():%Y-%m-%d}.json"
    body = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    name.write_text(body, encoding="utf-8", newline="\n")
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(
        yaml.safe_dump(queue, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
        newline="\n",
    )
    summary = {
        k: {f: v[f] for f in ("records", "fine_leaves", "fine_coverage")}
        | {"review": len(v["review_problems"])}  # type: ignore[arg-type]
        for k, v in report.items()
    }
    sys.stdout.buffer.write((json.dumps(summary, ensure_ascii=False) + "\n").encode())
    print(f"{len(records)} records -> {out}; report -> {name}; review -> {review}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
