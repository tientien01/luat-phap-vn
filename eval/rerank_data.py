"""Training data for the distilled reranker (plan M10 step 3).

Usage: uv run --env-file .env python eval/rerank_data.py --plan car=20,motorbike=10,...
  [--dev-rule point|clause|none] [--out DIR] [--max-cost USD]
For each sampled provision version a small LLM writes one question per style the
served reranker gets: "legal" (the rewritten question), "colloquial", and
"phrase" (the behavior as the agent looks it up, scored against record texts,
not chunks). Each question gets its source passage and hard negatives valid on
the same day; bge, the teacher, scores every pair and drops doubtful ones.

Leakage guard: no passage comes from a provision family the test split uses, and
no question is worded like a benchmark question (`Guard`, `too_close`).
Environment: AZURE_OPENAI_* with AZURE_OPENAI_DRAFT_DEPLOYMENT.
"""

import argparse
import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import Sample, load_samples
from eval.split import clause_key
from luatgt.generation.favorable import same_act
from luatgt.generation.generate import SAME_ACT
from luatgt.ingest.extract import Violation
from luatgt.ingest.fetch import utf8_stdio
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel

DEV_RULES = ("point", "clause", "none")
PROMPT_VERSION = "rerank-data-v2"
CURRENT = date(2026, 12, 23)  # as the dev runs
NEGATIVES = 8
STYLES = ("legal", "colloquial", "phrase")
RULE_LAWS = ("36/2024/QH15", "35/2024/QH15")
VEHICLE_NAMES = {
    "car": "xe ô tô",
    "motorbike": "xe mô tô, xe gắn máy (xe máy)",
    "tractor": "máy kéo, xe máy chuyên dùng",
    "bicycle": "xe đạp, xe đạp máy, xe thô sơ",
    "pedestrian": "người đi bộ",
}
PRICE = (0.40e-6, 1.60e-6)  # USD per token, gpt-4.1-mini list price

SYSTEM = (
    "Bạn viết câu tìm kiếm để huấn luyện hệ thống tra cứu luật giao thông đường bộ "
    "Việt Nam. Chỉ trả về một đối tượng JSON với đúng các khóa được yêu cầu, mỗi khóa "
    "là một chuỗi tiếng Việt. Mọi câu phải hỏi đúng nội dung của đoạn luật được cho, "
    "đủ chi tiết để phân biệt với các hành vi gần giống (mức tốc độ, nồng độ, loại "
    "giấy tờ, nơi vi phạm). Không nêu số điều, khoản, điểm, tên hay số văn bản, mức "
    "phạt, ngày tháng. Không chép nguyên văn cả đoạn."
)
KEYS = {
    "legal": '"legal": một câu hỏi đầy đủ, dùng từ ngữ pháp lý',
    "colloquial": '"colloquial": một câu hỏi như nhắn tin hỏi bạn bè, từ ngữ đời '
    "thường, ngắn gọn, không dùng cụm từ hành chính",
    "phrase": '"phrase": chỉ cụm từ nêu hành vi vi phạm, không phải câu hỏi, không nêu '
    "người vi phạm, tối đa 20 từ",
}
_CITES = re.compile(
    r"\b(?:điều|khoản|điểm) (?:\d|[a-zđ]\b)|nghị định|luật số|\d[\d.]* ?(?:đồng|triệu)",
    re.IGNORECASE,
)


# --- leakage guard ---------------------------------------------------------


def _nested(a: str, b: str) -> bool:
    """One id is the other, inside it, or holds it."""
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


@dataclass(frozen=True)
class Guard:
    """Provision ids no training passage may touch."""

    blocked: frozenset[str]

    def allows(self, provision_ids: Sequence[str]) -> bool:
        return not any(_nested(p, b) for p in provision_ids for b in self.blocked)


def make_guard(
    samples: Sequence[Sample], records: Sequence[Violation], dev_rule: str = "point"
) -> Guard:
    """Test gold blocks its whole clause, dev gold as `dev_rule` says; both
    block the same act of the same vehicle in other decrees and versions."""
    if dev_rule not in DEV_RULES:
        raise ValueError(f"dev_rule must be one of {DEV_RULES}, got {dev_rule!r}")
    blocked: set[str] = set()
    gold: set[str] = set()
    for s in samples:
        if s.split == "dev" and dev_rule == "none":
            continue
        by_clause = s.split == "test" or dev_rule == "clause"
        gold.update(s.gold_provision_ids)
        blocked.update(clause_key(p) if by_clause else p for p in s.gold_provision_ids)
    acts: dict[str | None, list[Violation]] = {}
    for r in records:
        if r.provision_id in gold:
            acts.setdefault(r.vehicle_type, []).append(r)
    for r in records:
        if (known := acts.get(r.vehicle_type)) and same_act(r, known, SAME_ACT):
            blocked.add(r.provision_id)
    return Guard(frozenset(blocked))


def _plain(text: str) -> str:
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    return " ".join(words)


def too_close(question: str, benchmark: Sequence[str], threshold: float = 0.8) -> bool:
    """The question is worded like a benchmark question."""
    a = _plain(question)
    for other in benchmark:
        m = SequenceMatcher(None, a, _plain(other), autojunk=False)
        if (
            m.real_quick_ratio() >= threshold
            and m.quick_ratio() >= threshold
            and m.ratio() >= threshold
        ):
            return True
    return False


# --- sampling and questions ------------------------------------------------


@dataclass(frozen=True)
class Source:
    chunk: Chunk
    record: Violation | None  # None: a rule of a law, with no fine
    day: date  # a day the version was valid

    @property
    def dated(self) -> bool:
        return self.chunk.valid_to is not None and self.chunk.valid_to <= CURRENT


@dataclass(frozen=True)
class Row:
    """One training question; candidates[0] is the source passage."""

    query: str
    style: str
    vehicle: str | None
    day: str
    provision_id: str
    candidates: tuple[str, ...]
    candidate_ids: tuple[tuple[str, ...], ...]
    kinds: tuple[str, ...]  # source | other_vehicle | neighbor | retrieved
    scores: tuple[float, ...]  # the teacher's


def _day_in(rng: random.Random, start: date, end: date | None) -> date:
    last = min(CURRENT, end - timedelta(days=1)) if end else CURRENT
    return start + timedelta(days=rng.randint(0, (last - start).days))


def pick_sources(
    chunks: Sequence[Chunk],
    records: Sequence[Violation],
    guard: Guard,
    plan: Mapping[str, int],
    rng: random.Random,
) -> list[Source]:
    """`plan`: how many per vehicle type, "other" (records with no vehicle) and
    "rule" (chunks of the road laws). One version per provision."""
    by_pid: dict[str, list[Chunk]] = {}
    for c in chunks:
        for pid in c.provision_ids:
            by_pid.setdefault(pid, []).append(c)
    pools: dict[str, list[tuple[Chunk, Violation | None]]] = {}
    for r in records:
        for c in by_pid.get(r.provision_id, []):
            if c.valid_from <= r.valid_from <= CURRENT and (
                c.valid_to is None or r.valid_from < c.valid_to
            ):
                pools.setdefault(r.vehicle_type or "other", []).append((c, r))
    for c in chunks:
        if c.document_id in RULE_LAWS and c.valid_from <= CURRENT:
            pools.setdefault("rule", []).append((c, None))
    out: list[Source] = []
    seen: set[str] = set()
    for kind, n in plan.items():
        pool = [(c, r) for c, r in pools.get(kind, []) if guard.allows(c.provision_ids)]
        rng.shuffle(pool)
        taken = 0
        for c, record in pool:
            pid = record.provision_id if record else c.provision_ids[0]
            if taken == n:
                break
            if pid in seen:
                continue
            seen.add(pid)
            taken += 1
            out.append(Source(c, record, _day_in(rng, c.valid_from, c.valid_to)))
        print(f"{kind}: {taken} of {len({c.provision_ids for c, _ in pool})} usable")
    return out


def prompt(source: Source) -> list[dict[str, str]]:
    styles = STYLES if source.record else STYLES[:2]
    lines = [f"Đoạn luật:\n{source.chunk.text}"]
    if source.record:
        lines.append(f"Hành vi cần hỏi: {source.record.behavior_text}")
        if name := VEHICLE_NAMES.get(source.record.vehicle_type or ""):
            lines.append(f'Hai câu hỏi phải nêu rõ người hỏi về: "{name}".')
        lines.append("Hai câu hỏi hỏi mức xử phạt của hành vi này.")
    lines.append(
        "Trả về JSON với các khóa:\n" + "\n".join(f"- {KEYS[s]}" for s in styles)
    )
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "\n\n".join(lines)},
    ]


def parse_questions(reply: str, source: Source) -> dict[str, str]:
    """Style -> question; a style whose text is missing or cites law is left out."""
    try:
        data = json.loads(reply[reply.find("{") : reply.rfind("}") + 1])
    except json.JSONDecodeError:
        return {}
    out = {}
    for style in STYLES if source.record else STYLES[:2]:
        text = data.get(style) if isinstance(data, dict) else None
        if isinstance(text, str) and text.strip() and not _CITES.search(text):
            out[style] = " ".join(text.split())
    return out


def with_date(question: str, day: date) -> str:
    return f"Ngày {day:%d/%m/%Y}, {question[0].lower()}{question[1:]}"


# --- candidates and teacher ------------------------------------------------


def _valid(item: Chunk | Violation, day: date) -> bool:
    return item.valid_from <= day and (item.valid_to is None or day < item.valid_to)


def pick_negatives(
    ranked: Sequence[Any],
    neighbors: Sequence[Any],
    other_vehicle: Sequence[Any],
    n: int = NEGATIVES,
) -> list[tuple[Any, str]]:
    """Up to 2 same acts of another vehicle, 2 neighbors, then the top
    retrieved passages; no passage twice."""
    out: list[tuple[Any, str]] = []
    texts: set[str] = set()

    def take(items: Sequence[Any], kind: str, limit: int) -> None:
        taken = 0
        for x in items:
            text = x.text if isinstance(x, Chunk) else x.behavior_text
            if taken < limit and len(out) < n and text not in texts:
                texts.add(text)
                out.append((x, kind))
                taken += 1

    take(other_vehicle, "other_vehicle", 2)
    take(neighbors, "neighbor", 2)
    take(ranked, "retrieved", n)
    return out


def clean(row: Row) -> tuple[Row | None, str]:
    """The teacher's veto: a question whose source it ranks below 3rd is dropped;
    a negative scoring as high as the source is likely right too, so it goes."""
    first, rest = row.scores[0], row.scores[1:]
    if sum(s >= first for s in rest) >= 3:
        return None, "source below 3rd"
    keep = [0] + [i for i, s in enumerate(rest, 1) if s < first]
    if len(keep) < 4:
        return None, "under 3 negatives"
    fields = {
        name: tuple(getattr(row, name)[i] for i in keep)
        for name in ("candidates", "candidate_ids", "kinds", "scores")
    }
    return Row(**{**asdict(row), **fields}), ""


def review_sheet(rows: Sequence[Row], n: int, seed: int) -> str:
    picks = random.Random(seed).sample(list(rows), min(n, len(rows)))
    out = ["# Mẫu dữ liệu train để đọc duyệt", ""]
    for i, r in enumerate(picks, 1):
        hard = max(range(1, len(r.scores)), key=lambda j: r.scores[j])
        wrong = f"{r.candidate_ids[hard][0]}, {r.kinds[hard]}, bge {r.scores[hard]:.3f}"
        out += [
            f"## {i}. [{r.style}] {r.query}",
            "",
            f"- **Đoạn đúng** ({r.provision_id}, bge {r.scores[0]:.3f}):",
            "  > " + r.candidates[0].replace("\n", "\n  > "),
            f"- **Đoạn sai khó nhất** ({wrong}):",
            "  > " + r.candidates[hard].replace("\n", "\n  > "),
            "- Nhận xét:",
            "",
        ]
    return "\n".join(out)


def make_rows(
    sources: Sequence[Source],
    chat: ChatModel,
    pipeline: Any,
    guard: Guard,
    benchmark: Sequence[str],
    teacher: Any,
    max_cost: float,
) -> tuple[list[Row], Counter[str]]:
    from luatgt.agent.backends import MATCH_CACHE, behavior_matcher

    records = list(pipeline.records)
    match = behavior_matcher(records, pipeline.dense.embedder, None, MATCH_CACHE)
    usage: Mapping[str, int] = getattr(chat, "usage", None) or {}
    stats: Counter[str] = Counter()
    rows: list[Row] = []
    for s in sources:
        if cost(usage) > max_cost:
            raise SystemExit(f"--max-cost {max_cost}: stopped at {cost(usage):.3f} USD")
        questions = parse_questions(chat.chat(prompt(s)), s)
        stats["asked"] += len(STYLES) if s.record else 2
        r, pid = s.record, s.chunk.provision_ids[0]
        if r:
            pid = r.provision_id
        day_records = [x for x in records if _valid(x, s.day)]
        twins: list[Violation] = []
        if r and r.vehicle_type:
            for vehicle in VEHICLE_NAMES:
                pool = [x for x in day_records if x.vehicle_type == vehicle]
                twin = same_act(r, pool, SAME_ACT) if pool else None
                if twin and vehicle != r.vehicle_type:
                    twins.append(twin)
        for style, question in questions.items():
            if too_close(question, benchmark):
                stats["dropped: close to a benchmark question"] += 1
                continue
            query = question
            source: Any = s.chunk
            if style == "phrase" and r:
                source = r
                found: Sequence[Any] = [
                    x
                    for x, _ in match(
                        query,
                        [x for x in day_records if x.vehicle_type == r.vehicle_type],
                        20,
                    )
                ]
                # a record's text names no vehicle, so a twin reads the same; the
                # agent filters by vehicle before it ranks
                others: Sequence[Any] = []
                units: Sequence[Any] = [
                    x for x in day_records if x.vehicle_type == r.vehicle_type
                ]
            else:
                if s.dated:
                    query = with_date(question, s.day)
                vehicle_type = r.vehicle_type if r else None
                found = [
                    c for c, _ in pipeline.rank(query, (s.day, s.day), vehicle_type, 30)
                ]
                units = [c for c in pipeline.chunks if _valid(c, s.day)]
                wanted = {t.provision_id for t in twins}
                others = [c for c in units if wanted & set(c.provision_ids)]
            clause = clause_key(pid)

            def usable(x: Any, pid: str = pid) -> bool:
                ids = _ids(x)
                return guard.allows(ids) and not any(_nested(i, pid) for i in ids)

            near = [x for x in units if usable(x) and clause_key(_ids(x)[0]) == clause]
            chosen = pick_negatives(
                [x for x in found if usable(x)],
                near,
                [x for x in others if usable(x)],
            )
            items = [(source, "source"), *chosen]
            texts = [
                x.text if isinstance(x, Chunk) else x.behavior_text for x, _ in items
            ]
            row = Row(
                query,
                style,
                r.vehicle_type if r else None,
                s.day.isoformat(),
                pid,
                tuple(texts),
                tuple(_ids(x) for x, _ in items),
                tuple(kind for _, kind in items),
                tuple(teacher.score(query, texts)),
            )
            kept, why = clean(row)
            if kept is None:
                stats[f"dropped: {why}"] += 1
                stats[f"  {style}"] += 1
            else:
                stats["negatives removed"] += len(row.scores) - len(kept.scores)
                rows.append(kept)
        stats["dropped: unusable reply"] += (3 if r else 2) - len(questions)
    return rows, stats


def _ids(x: Any) -> tuple[str, ...]:
    return x.provision_ids if isinstance(x, Chunk) else (x.provision_id,)


def cost(usage: Mapping[str, int]) -> float:
    return (
        usage.get("prompt_tokens", 0) * PRICE[0]
        + usage.get("completion_tokens", 0) * PRICE[1]
    )


def parse_plan(text: str, kinds: Collection[str]) -> dict[str, int]:
    plan = {k: int(v) for k, v in (part.split("=") for part in text.split(","))}
    if unknown := set(plan) - set(kinds):
        raise ValueError(f"--plan: unknown {sorted(unknown)}")
    return plan


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", required=True)
    p.add_argument("--dev-rule", choices=DEV_RULES, default="point")
    p.add_argument("--out", type=Path, default=Path("data/processed/rerank/pilot"))
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--max-cost", type=float, default=0.5)
    p.add_argument("--review", type=int, default=50)
    args = p.parse_args(argv)
    plan = parse_plan(args.plan, (*VEHICLE_NAMES, "other", "rule"))

    os.environ.pop("DATABASE_URL", None)  # the local corpus
    from eval.rerank_bench import DATASET, _NoModel
    from eval.run_agent_eval import build_e12
    from luatgt.llm import AzureChat, CachedChat
    from luatgt.retrieval.rerank import CachedReranker

    deployment = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
    if not deployment:
        print("missing AZURE_OPENAI_DRAFT_DEPLOYMENT", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    samples = load_samples(DATASET)
    pipeline = build_e12(
        _NoModel(),
        Path("data/processed/consolidated"),
        Path("data/processed/violations.jsonl"),
        "int8",
    ).pipeline
    teacher = CachedReranker(pipeline.reranker.inner, args.out / "teacher-cache.json")
    pipeline.reranker = None
    guard = make_guard(samples, pipeline.records, args.dev_rule)
    rng = random.Random(args.seed)
    sources = pick_sources(pipeline.chunks, pipeline.records, guard, plan, rng)
    chat = CachedChat(AzureChat(deployment), args.out / "draft-cache.json")
    benchmark = [s.question for s in samples]
    rows, stats = make_rows(
        sources, chat, pipeline, guard, benchmark, teacher, args.max_cost
    )
    text = "".join(json.dumps(asdict(r), ensure_ascii=False) + "\n" for r in rows)
    (args.out / "rows.jsonl").write_text(text, encoding="utf-8", newline="\n")
    sheet = review_sheet(rows, args.review, args.seed)
    (args.out / "review.md").write_text(sheet, encoding="utf-8", newline="\n")
    usage = dict(getattr(chat, "usage", None) or {})
    record = {
        "prompt_version": PROMPT_VERSION,
        "deployment": deployment,
        "teacher": teacher.name,
        "dev_rule": args.dev_rule,
        "plan": plan,
        "seed": args.seed,
        "sources": len(sources),
        "rows": len(rows),
        "styles": dict(Counter(r.style for r in rows)),
        "negative_kinds": dict(Counter(k for r in rows for k in r.kinds[1:])),
        "stats": dict(stats),
        "usage": usage,  # billed calls of this run only, not cached ones
        "usd": round(cost(usage), 5),
    }
    (args.out / "run.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps(record, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
