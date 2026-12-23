"""Draft benchmark v3 group F, multi-violation totals (SPEC §11.6, plan M9a
step 1).

Combinations of 2–4 violation records (`data/processed/violations.jsonl`) for
one vehicle and date; gold rows come from the records, the gold total from
`eval/gold_total.py`; the LLM only words the question. Dev and test draw from
disjoint clause pools: a clause cited by `--base` keeps its split there, other
clauses go to a split by a seeded hash. Writes `drafts.jsonl` and `review.md`
(the official text valid at as_of beside each row) for the maintainer review.
All sampling happens before the first LLM call; a pool too small for the mix
writes nothing.

Usage: uv run python eval/draft_multi.py --current YYYY-MM-DD [--seed N]
[--out DIR] [--violations PATH] [--corpus DIR] [--base PATH] [--per-split N]
[--force]
Environment: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION and AZURE_OPENAI_DRAFT_DEPLOYMENT (the small model,
SPEC §8.1).
"""

import argparse
import hashlib
import os
import random
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.draft import chat_reply
from eval.gold_total import POINTS_FROM, GoldRow, compute_total, gold_answer, vnd
from eval.schema import SPLITS, DatasetError, Sample, dump_samples, load_samples
from eval.split import clause_key
from eval.validate_dataset import load_corpus, version_at
from luatgt.ingest.consolidate import Version
from luatgt.ingest.extract import Violation, load_violations
from luatgt.ingest.fetch import utf8_stdio
from luatgt.llm import AzureChat, ChatModel, LLMConfigError

PROMPT_VERSION = "draft-f-v2"
VEHICLES = ("motorbike", "car")
VEHICLE_NAMES = {"motorbike": "xe mô tô, xe gắn máy", "car": "xe ô tô"}
STYLES_F = ("legal", "colloquial")
TRIES = 200  # seeded slot redraws per split before a pool counts as too small
NESTED_TRIES = 20  # re-picks to avoid a question nested in an earlier one
MAX_REUSE = 5  # drafts per split that may use one clause
PER_SPLIT = 44  # 40 kept per split after review, plus spare
K_MIX = {2: 18, 3: 18, 4: 8}  # rows per question, out of PER_SPLIT
EXTRA_KS = (3, 4)  # rows per extra draft (`--extra`), cycled


@dataclass(frozen=True)
class Period:
    name: str
    start: date
    end: date | None  # exclusive; None = up to --current, inclusive


PERIODS = (
    Period("46/2016", date(2016, 8, 1), date(2020, 1, 1)),
    Period("100/2019", date(2020, 1, 1), date(2022, 1, 1)),
    Period("100/2019 sửa đổi", date(2022, 1, 1), date(2025, 1, 1)),
    Period("168/2024", date(2025, 1, 1), date(2026, 8, 15)),
    Period("168/2024 sửa đổi", date(2026, 8, 15), None),
)
PERIOD_MIX = (3, 5, 8, 12, 16)  # out of PER_SPLIT, in PERIODS order
# one question names at most one behavior per exclusive topic (plan M9a step 1)
TOPICS = {"speed": "tốc độ", "alcohol": "nồng độ cồn"}
# money only ("300.000 đồng", "300000 đồng", "5 triệu đồng", "300.000đ"), not
# km/h, mg, % or other numbers
_AMOUNT = re.compile(
    r"(?<![\w.,])\d[\d.,]*\s*(?:(?:triệu|nghìn|ngàn|tỷ)\s*)?(?:đồng|đ)(?!\w)",
    re.IGNORECASE,
)
# a label the model may put before the question: "Câu hỏi:", "Question 1:"
_LABEL = re.compile(r"^\s*(?:câu hỏi|question)\s*\d*\s*[:：.-]\s*", re.IGNORECASE)
_QUOTES = "\"“”'«»"

SYSTEM_STYLE = {
    "legal": "Viết rõ ràng, đầy đủ như một câu hỏi gửi luật sư.",
    "colloquial": (
        "Viết bằng văn nói đời thường như người dân hỏi trên mạng, không dùng "
        "thuật ngữ pháp lý."
    ),
}


@dataclass(frozen=True)
class Plan:
    """One draft before the LLM words it."""

    id: str
    split: str
    period: Period
    as_of: date
    vehicle: str
    style: str
    records: tuple[Violation, ...]


def behavior(v: Violation) -> str:
    """Behavior text for the prompt: the record's, verbatim."""
    return v.behavior_text


def eligible(v: Violation) -> bool:
    """§11.6 source records: a road vehicle, an individual's fine, no residual
    row; and a behavior text with no amount (a Clause record's text carries
    its fine) and no cross-reference the LLM cannot word."""
    return (
        v.vehicle_type in VEHICLES
        and v.fine_min is not None
        and v.fine_max is not None
        and "trừ các hành vi" not in v.behavior_text
        and "quy định tại" not in v.behavior_text
        and not _AMOUNT.search(v.behavior_text)
        and (v.suspension_min_months is None) == (v.suspension_max_months is None)
    )


def _valid(v: Violation, day: date) -> bool:
    return v.valid_from <= day and (v.valid_to is None or day < v.valid_to)


def _topics(v: Violation) -> set[str]:
    text = v.behavior_text.lower()
    return {t for t, word in TOPICS.items() if word in text}


def allocate(total: int, weights: Sequence[int]) -> list[int]:
    """`total` split in proportion to `weights`, largest remainder (ties: first)."""
    whole = sum(weights)
    quotas = [total * w / whole for w in weights]
    out = [int(q) for q in quotas]
    order = sorted(range(len(weights)), key=lambda i: (-(quotas[i] - out[i]), i))
    for i in order[: total - sum(out)]:
        out[i] += 1
    return out


def _overlaps(v: Violation, period: Period, current: date) -> bool:
    end = current + timedelta(days=1) if period.end is None else period.end
    return v.valid_from < end and (v.valid_to is None or v.valid_to > period.start)


def _hash(seed: int, key: str) -> bytes:
    return hashlib.sha256(f"{seed}:{key}".encode()).digest()


def clause_pools(
    records: Sequence[Violation],
    base: Sequence[Sample],
    seed: int,
    current: date | None = None,
) -> dict[str, str]:
    """Clause key -> split. A key cited in `base` keeps that split (first
    citation wins). The others are balanced: each (period, vehicle) cell
    should hold as many usable clauses in dev as in test. Keys go in order of
    their scarcest cell (seeded hash breaks ties), each to the split that is
    behind over its cells; an even score goes by the seeded hash."""
    day = current or max((v.valid_from for v in records), default=date.min)
    out: dict[str, str] = {}
    for s in base:
        for pid in s.gold_provision_ids:
            out.setdefault(clause_key(pid), s.split)
    cells: dict[str, set[tuple[str, str]]] = {}
    for v in records:
        key = clause_key(v.provision_id)
        mine = cells.setdefault(key, set())
        for period in PERIODS:
            if period.start <= day and _overlaps(v, period, day):
                mine.add((period.name, str(v.vehicle_type)))
    size: Counter[tuple[str, str]] = Counter(c for cs in cells.values() for c in cs)
    count: dict[str, Counter[tuple[str, str]]] = {sp: Counter() for sp in SPLITS}
    for key, cs in cells.items():
        if key in out:
            count[out[key]].update(cs)
    free = [k for k in cells if k not in out]
    free.sort(
        key=lambda k: (min((size[c] for c in cells[k]), default=0), _hash(seed, k))
    )
    for key in free:
        cs = cells[key]
        lead = sum(count["dev"][c] - count["test"][c] for c in cs)
        if lead == 0:
            split = SPLITS[_hash(seed, key)[0] % 2]
        else:
            split = "test" if lead > 0 else "dev"
        out[key] = split
        count[split].update(cs)
    return out


def _spread(rng: random.Random, n: int, values: Sequence[object]) -> list[object]:
    """`n` values, as even as possible (± 1), in random order."""
    out = [values[i % len(values)] for i in range(n)]
    rng.shuffle(out)
    return out


def _day(rng: random.Random, period: Period, current: date) -> date:
    if period.end is None:
        return current
    last = min(period.end - timedelta(days=1), current)
    return period.start + timedelta(days=rng.randint(0, (last - period.start).days))


def plan(
    violations: Sequence[Violation],
    base: Sequence[Sample],
    current: date,
    seed: int = 0,
    per_split: int = PER_SPLIT,
) -> tuple[list[Plan], list[str]]:
    """Every draft's split, period, as_of, vehicle, style and records; and the
    problems (a period/split pool too small for the mix)."""
    rng = random.Random(seed)
    records = [v for v in violations if eligible(v)]
    pools = clause_pools(records, base, seed, current)
    problems = [
        f"period {p.name}: starts after --current {current}"
        for p in PERIODS
        if p.start > current
    ]
    if problems:
        return [], problems
    ks = [
        k
        for k, n in zip(K_MIX, allocate(per_split, list(K_MIX.values())), strict=True)
        for _ in range(n)
    ]
    periods = [
        p
        for p, n in zip(PERIODS, allocate(per_split, PERIOD_MIX), strict=True)
        for _ in range(n)
    ]
    out: list[Plan] = []
    earlier: list[frozenset[str]] = []  # behavior sets of the splits done
    for split in SPLITS:
        own = [v for v in records if pools[clause_key(v.provision_id)] == split]
        # a slot draw (k, vehicle, date per question) can ask a small pool for
        # more clauses than it has; redraw, seeded, before giving up
        for _ in range(TRIES):
            got, problem = _draw(rng, split, own, ks, periods, current, earlier)
            if problem is None:
                break
        if problem is not None:
            problems.append(problem)
            continue
        earlier += [frozenset(v.behavior_text for v in p.records) for p in got]
        rng.shuffle(got)  # ids in random slot order: a cut keeps every period
        out += [replace(p, id=f"F{len(out) + i:03d}") for i, p in enumerate(got, 1)]
    return out, problems


def plan_extra(
    violations: Sequence[Violation],
    base: Sequence[Sample],
    drafts: Sequence[Sample],
    current: date,
    split: str,
    n: int,
    seed: int = 0,
) -> tuple[list[Plan], list[str]]:
    """`n` more drafts of one split after a reviewed run: same clause pools
    (same seed), the split's existing clause uses count toward MAX_REUSE, no
    behavior set repeating or nesting an existing draft's, ids after the
    last. k cycles EXTRA_KS (a review drops rows, so k>=3 runs short)."""
    rng = random.Random(f"extra:{seed}:{split}:{len(drafts)}")
    records = [v for v in violations if eligible(v)]
    pools = clause_pools(records, base, seed, current)
    own = [v for v in records if pools[clause_key(v.provision_id)] == split]
    by_pid: dict[str, list[Violation]] = {}
    for v in records:
        by_pid.setdefault(v.provision_id, []).append(v)

    def behaviors(d: Sample) -> frozenset[str]:
        return frozenset(
            v.behavior_text
            for r in d.gold_rows or ()
            for v in by_pid.get(r.provision_id, ())
            if _valid(v, d.as_of)
        )

    used = Counter(
        clause_key(r.provision_id)
        for d in drafts
        if d.split == split
        for r in d.gold_rows or ()
    )
    ks = [EXTRA_KS[i % len(EXTRA_KS)] for i in range(n)]
    periods = [
        p
        for p, c in zip(PERIODS, allocate(n, PERIOD_MIX), strict=True)
        for _ in range(c)
    ]
    earlier = [behaviors(d) for d in drafts]
    for _ in range(TRIES):
        got, problem = _draw(rng, split, own, ks, periods, current, earlier, used)
        if problem is None:
            break
    if problem is not None:
        return [], [problem]
    rng.shuffle(got)
    last = max((int(d.id[1:]) for d in drafts), default=0)
    return [replace(p, id=f"F{last + i:03d}") for i, p in enumerate(got, 1)], []


def _pick(
    pool: Sequence[Violation], k: int, used: Counter[str]
) -> tuple[list[Violation], int]:
    """Up to `k` records of distinct clauses and topics, each clause under
    MAX_REUSE; and how many usable clauses the pool had."""
    picked: list[Violation] = []
    keys: set[str] = set()
    topics: set[str] = set()
    for v in pool:
        key = clause_key(v.provision_id)
        if key in keys or used[key] >= MAX_REUSE or _topics(v) & topics:
            continue
        picked.append(v)
        keys.add(key)
        topics |= _topics(v)
        if len(picked) == k:
            break
    return picked, len(keys)


def _fresh_set(
    rng: random.Random,
    pool: Sequence[Violation],
    k: int,
    used: Counter[str],
    sets: Sequence[frozenset[str]],
    picked: list[Violation],
) -> list[Violation]:
    """`picked`, or a seeded re-pick whose behaviors neither repeat, contain
    nor sit inside an earlier question's in either split (a near-duplicate
    question; one behavior text can recur across decrees); `picked` when
    NESTED_TRIES re-picks find none."""

    def nested(rows: Sequence[Violation]) -> bool:
        keys = frozenset(v.behavior_text for v in rows)
        return any(keys <= old or old <= keys for old in sets)

    if not nested(picked):
        return picked
    order = list(pool)
    for _ in range(NESTED_TRIES):
        rng.shuffle(order)
        order.sort(key=lambda v: used[clause_key(v.provision_id)])
        again, _ = _pick(order, k, used)
        if len(again) == k and not nested(again):
            return again
    return picked


def vehicle_slots(
    rng: random.Random,
    own: Sequence[Violation],
    periods: Sequence[Period],
    current: date,
) -> list[str]:
    """A vehicle per slot: each period's slots split between the vehicles in
    proportion to their usable clauses in this split's pool (largest
    remainder, seeded tie-break), in random order within the period."""
    out: list[str] = []
    for period in dict.fromkeys(periods):
        n = sum(p == period for p in periods)
        sizes = {
            veh: len(
                {
                    clause_key(v.provision_id)
                    for v in own
                    if v.vehicle_type == veh and _overlaps(v, period, current)
                }
            )
            for veh in VEHICLES
        }
        order = list(VEHICLES)
        rng.shuffle(order)
        if not any(sizes.values()):
            sizes = dict.fromkeys(VEHICLES, 1)
        counts = allocate(n, [sizes[veh] for veh in order])
        slots = [veh for veh, c in zip(order, counts, strict=True) for _ in range(c)]
        rng.shuffle(slots)
        out += slots
    return out


def _draw(
    rng: random.Random,
    split: str,
    own: Sequence[Violation],
    ks: Sequence[int],
    periods: Sequence[Period],
    current: date,
    earlier: Sequence[frozenset[str]] = (),
    used_before: Mapping[str, int] | None = None,
) -> tuple[list[Plan], str | None]:
    """One split's drafts, or the first slot its pool cannot fill. A slot
    whose vehicle pool cannot fill it (MAX_REUSE included) takes the other
    vehicle before the draw fails. `used_before`: clause uses of drafts that
    already exist in this split (extra drafts)."""
    used: Counter[str] = Counter(used_before or {})
    sets: list[frozenset[str]] = list(earlier)
    k_order = list(ks)
    rng.shuffle(k_order)
    vehicles = vehicle_slots(rng, own, periods, current)
    styles = _spread(rng, len(periods), STYLES_F)
    out: list[Plan] = []
    for i, period in enumerate(periods):
        k = k_order[i]
        as_of = _day(rng, period, current)
        first = vehicles[i]
        tried = []
        for vehicle in (first, *(v for v in VEHICLES if v != first)):
            pool = [v for v in own if v.vehicle_type == vehicle and _valid(v, as_of)]
            rng.shuffle(pool)
            pool.sort(key=lambda v: used[clause_key(v.provision_id)])
            picked, usable = _pick(pool, k, used)
            if len(picked) == k:
                picked = _fresh_set(rng, pool, k, used, sets, picked)
                break
            tried.append(f"{vehicle} {usable}")
        else:
            return [], (
                f"period {period.name} split {split}: pool at {as_of} has "
                f"{', '.join(tried)} usable clauses (reuse cap {MAX_REUSE}), want {k}"
            )
        used.update(clause_key(v.provision_id) for v in picked)
        sets.append(frozenset(v.behavior_text for v in picked))
        out.append(
            Plan("", split, period, as_of, vehicle, str(styles[i]), tuple(picked))
        )
    return out, None


def pool_sizes(
    violations: Sequence[Violation],
    base: Sequence[Sample],
    current: date,
    seed: int = 0,
) -> dict[tuple[str, str, str], int]:
    """(period, vehicle, split) -> clause keys usable at the period's first day
    (the last period: at `current`); for reports."""
    records = [v for v in violations if eligible(v)]
    pools = clause_pools(records, base, seed, current)
    out: dict[tuple[str, str, str], int] = {}
    for p in PERIODS:
        day = current if p.end is None else p.start
        for vehicle in VEHICLES:
            for split in SPLITS:
                out[(p.name, vehicle, split)] = len(
                    {
                        clause_key(v.provision_id)
                        for v in records
                        if v.vehicle_type == vehicle
                        and _valid(v, day)
                        and pools[clause_key(v.provision_id)] == split
                    }
                )
    return out


def gold_rows(p: Plan) -> tuple[GoldRow, ...]:
    return tuple(
        GoldRow(
            v.provision_id,
            v.fine_min or 0,
            v.fine_max or 0,
            v.points_deducted if p.as_of >= POINTS_FROM else None,
            v.suspension_min_months,
            v.suspension_max_months,
        )
        for v in p.records
    )


def prompt(p: Plan) -> str:
    lines = [
        f"Phương tiện: {VEHICLE_NAMES[p.vehicle]}",
        "Các hành vi vi phạm cùng lúc:",
    ]
    lines += [f"{i}. {behavior(v)}" for i, v in enumerate(p.records, 1)]
    if p.period.end is None:
        when = "Câu hỏi hỏi về mức phạt hiện nay, không nêu ngày."
    else:
        lines.append(f"Ngày vi phạm: {p.as_of:%d/%m/%Y}")
        when = "Câu hỏi phải nêu rõ ngày vi phạm đó."
    lines += [
        "Viết một câu hỏi của người bị dừng xe vì cùng lúc vi phạm tất cả các hành "
        "vi trên, hỏi tổng mức phạt. Câu hỏi phải nêu loại xe và đúng một hành vi "
        'cụ thể cho mỗi mục trên: nếu một mục liệt kê nhiều trường hợp ("hoặc", '
        '"một trong các", dấu chấm phẩy), chỉ chọn một trường hợp; diễn đạt '
        "ngắn gọn, tự nhiên. " + when,
        SYSTEM_STYLE[p.style],
        "Chỉ trả về một câu hỏi trên một dòng, không ghi nhãn, không giải thích.",
    ]
    return "\n".join(lines)


def clean_question(reply: str) -> str:
    """The whole reply as one line: lines joined by a space, a leading label
    ("Câu hỏi:") and surrounding quotes removed."""
    text = " ".join(line.strip() for line in reply.splitlines() if line.strip())
    text = text.strip().strip(_QUOTES).strip()
    text = _LABEL.sub("", text)
    return text.strip().strip(_QUOTES).strip()


def missing_versions(
    plans: Sequence[Plan], corpus: Mapping[str, Sequence[Version]]
) -> list[str]:
    """A problem per row or source id with no version valid at its as_of."""
    out = []
    for p in plans:
        for v in p.records:
            for pid in dict.fromkeys((*v.source_ids, v.provision_id)):
                if version_at(corpus.get(pid, ()), p.as_of) is None:
                    out.append(f"{p.id}: {pid} has no version valid at {p.as_of}")
    return out


def sample(p: Plan, question: str) -> Sample:
    rows = gold_rows(p)
    total = compute_total(rows, p.as_of)
    return Sample(
        id=p.id,
        question=question,
        as_of=p.as_of,
        gold_provision_ids=tuple(r.provision_id for r in rows),
        gold_answer=gold_answer(rows, total),
        category="F",
        vehicle_type=p.vehicle,
        split=p.split,
        style=p.style,
        gold_rows=rows,
        gold_total=total,
    )


def _text(corpus: Mapping[str, Sequence[Version]], pid: str, day: date) -> str:
    v = version_at(corpus.get(pid, ()), day)
    if v is None:  # main() checks every id before drafting (missing_versions)
        raise ValueError(f"{pid} has no version valid at {day}")
    return v.content


def _opt(n: int | None) -> str:
    return "—" if n is None else str(n)


def review_block(
    s: Sample,
    corpus: Mapping[str, Sequence[Version]],
    sources: Mapping[str, Sequence[str]] | None = None,
) -> list[str]:
    """One F block; `sources` maps a row id to its record's source ids (the
    clause, the point, the clause that sets points or suspension)."""
    assert s.gold_rows is not None and s.gold_total is not None
    lines = [
        f"## {s.id}",
        f"- Câu hỏi: {s.question}",
        f"- as_of: {s.as_of} · split: {s.split} · xe: {s.vehicle_type}",
    ]
    for i, r in enumerate(s.gold_rows, 1):
        susp = (
            "—"
            if r.suspension_max_months is None
            else f"{_opt(r.suspension_min_months)}–{r.suspension_max_months} tháng"
        )
        lines.append(
            f"- Dòng {i}: {r.provision_id} · phạt {vnd(r.fine_min)}–"
            f"{vnd(r.fine_max)} đồng · điểm {_opt(r.points)} · tước {susp}"
        )
        parent = clause_key(r.provision_id)
        chain = [parent, r.provision_id] if parent != r.provision_id else [parent]
        ids = dict.fromkeys([*(sources or {}).get(r.provision_id, chain), *chain])
        lines += [f"  > [{pid}] {_text(corpus, pid, s.as_of)}" for pid in ids]
    t = s.gold_total
    lines += [
        f"- Tổng: {vnd(t.fine_min)}–{vnd(t.fine_max)} đồng · điểm {_opt(t.points)}",
        "- [ ] giữ  [ ] sửa  [ ] bỏ",
        "",
    ]
    return lines


def review_sheet(
    samples: Sequence[Sample],
    corpus: Mapping[str, Sequence[Version]],
    header: Sequence[str],
    sources: Mapping[str, Mapping[str, Sequence[str]]] | None = None,
) -> str:
    """`sources`: sample id -> row id -> source ids."""
    lines = ["# Eval v3 group F drafts: human review (plan M9a, step 1)", ""]
    lines += [*header, ""]
    lines += [
        (
            "Kiểm từng dòng với văn bản chính thức. Sửa: `- Sửa dòng N: fine_min=…, "
            "fine_max=…, points=…, suspension=a-b` (points=none, suspension=none "
            "để xoá); `- Bỏ dòng N`; `- Sửa câu hỏi: …`; `- Văn nói: …`."
        ),
        "",
    ]
    for s in samples:
        lines += review_block(s, corpus, (sources or {}).get(s.id))
    return "\n".join(lines)


def _chat() -> ChatModel:
    deployment = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
    if not deployment:
        raise LLMConfigError(
            "missing environment variables: AZURE_OPENAI_DRAFT_DEPLOYMENT"
        )
    return AzureChat(deployment)


def _extra(args: argparse.Namespace, chat: ChatModel | None) -> int:
    """`--extra N --extra-split S`: append N drafts of split S to an existing
    drafts.jsonl and review.md; the reviewed text is left byte-identical."""
    drafts_path, review_path = args.out / "drafts.jsonl", args.out / "review.md"
    if args.extra < 1 or args.extra_split not in SPLITS:
        print(
            f"--extra {args.extra} --extra-split {args.extra_split!r}: want N >= 1 "
            f"and a split in {SPLITS}",
            file=sys.stderr,
        )
        return 1
    if not drafts_path.is_file() or not review_path.is_file():
        print(f"{args.out}: --extra needs drafts.jsonl and review.md", file=sys.stderr)
        return 1
    try:
        violations = load_violations(args.violations)
        base = load_samples(args.base)
        drafts = load_samples(drafts_path)
    except (DatasetError, OSError, ValueError, KeyError, TypeError) as e:
        print(e, file=sys.stderr)
        return 1
    corpus = load_corpus(args.corpus)
    plans, problems = plan_extra(
        violations, base, drafts, args.current, args.extra_split, args.extra, args.seed
    )
    problems += missing_versions(plans, corpus)
    if problems:
        for msg in problems:
            print(msg, file=sys.stderr)
        return 1
    if chat is None:
        try:
            chat = _chat()
        except LLMConfigError as e:
            print(e, file=sys.stderr)
            return 1
    new: list[Sample] = []
    for p in plans:
        question = clean_question(chat_reply(chat, prompt(p)))
        if not question:
            print(f"{p.id}: empty question from {chat.name}", file=sys.stderr)
            return 1
        new.append(sample(p, question))
    dump_samples([*drafts, *new], drafts_path)
    sources = {p.id: {v.provision_id: v.source_ids for v in p.records} for p in plans}
    blocks = [line for s in new for line in review_block(s, corpus, sources.get(s.id))]
    old = review_path.read_text(encoding="utf-8")
    sep = "" if old.endswith("\n") else "\n"
    review_path.write_text(
        old + sep + "\n".join(blocks), encoding="utf-8", newline="\n"
    )
    print(f"{args.out}: {len(new)} extra {args.extra_split} drafts ({chat.name})")
    return 0


def main(argv: Sequence[str] | None = None, chat: ChatModel | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", type=date.fromisoformat, required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=Path("eval/data/drafts-f"))
    parser.add_argument(
        "--violations", type=Path, default=Path("data/processed/violations.jsonl")
    )
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    parser.add_argument(
        "--base", type=Path, default=Path("eval/data/luatgt-temporalqa-v2.jsonl")
    )
    parser.add_argument("--per-split", type=int, default=PER_SPLIT)
    parser.add_argument(
        "--force", action="store_true", help="overwrite an existing review.md"
    )
    parser.add_argument(
        "--extra", type=int, default=0, help="append N drafts after a reviewed run"
    )
    parser.add_argument("--extra-split", default="", help="split of the extras")
    args = parser.parse_args(argv)
    if args.extra or args.extra_split:
        return _extra(args, chat)
    if (args.out / "review.md").exists() and not args.force:
        print(
            f"{args.out / 'review.md'}: exists (human review); pass --force",
            file=sys.stderr,
        )
        return 1
    if args.per_split < 1:
        print(f"--per-split {args.per_split}: must be positive", file=sys.stderr)
        return 1
    try:
        violations = load_violations(args.violations)
        base = load_samples(args.base)
    except (DatasetError, OSError, ValueError, KeyError, TypeError) as e:
        print(e, file=sys.stderr)
        return 1
    corpus = load_corpus(args.corpus)
    if not corpus:
        print(f"{args.corpus}: no consolidated corpus (*.json)", file=sys.stderr)
        return 1
    plans, problems = plan(violations, base, args.current, args.seed, args.per_split)
    if problems:
        for msg in problems:
            print(msg, file=sys.stderr)
        return 1  # nothing written, no LLM call spent
    if problems := missing_versions(plans, corpus):
        for msg in problems:
            print(msg, file=sys.stderr)
        return 1
    if chat is None:
        try:
            chat = _chat()
        except LLMConfigError as e:
            print(e, file=sys.stderr)
            return 1
    samples: list[Sample] = []
    for p in plans:
        question = clean_question(chat_reply(chat, prompt(p)))
        if not question:
            problems.append(f"{p.id}: empty question from {chat.name}")
            continue
        samples.append(sample(p, question))
    if problems:
        for msg in problems:
            print(msg, file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    dump_samples(samples, args.out / "drafts.jsonl")
    header = [
        (
            f"Model: {chat.name}; prompt: {PROMPT_VERSION}; seed: {args.seed}; "
            f"current: {args.current}; per split: {args.per_split}."
        ),
        (
            f"Clause pools: clauses of {args.base} keep their split; others are "
            "balanced per period and vehicle (seeded)."
        ),
    ]
    sources = {p.id: {v.provision_id: v.source_ids for v in p.records} for p in plans}
    (args.out / "review.md").write_text(
        review_sheet(samples, corpus, header, sources), encoding="utf-8", newline="\n"
    )
    by_split = {sp: sum(s.split == sp for s in samples) for sp in SPLITS}
    print(f"{args.out}: {len(samples)} drafts {by_split}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
