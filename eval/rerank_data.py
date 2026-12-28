"""Training data for the distilled reranker (plan M10 step 3).

Usage: uv run --env-file .env python eval/rerank_data.py --plan car=20,motorbike=10,...
  [--dev-rule point|clause|none] [--out DIR] [--max-cost USD]
For each sampled provision version a small LLM writes one question per style the
served reranker gets: "legal" (the rewritten question), "colloquial", and
"phrase" (the behavior as the agent looks it up, scored against record texts,
not chunks). Each question gets its source passage and hard negatives valid on
the same day. bge, the teacher, scores every pair; then a second LLM call reads
the questions beside the passages, unlabelled, and says which answer which: a
question that misses its source or fits several passages is dropped.

Leakage guard: no passage comes from a provision family the test split uses, or
repeats its wording, and no question is worded like a benchmark question
(`Guard`, `too_close`).
Environment: AZURE_OPENAI_* with AZURE_OPENAI_DRAFT_DEPLOYMENT.
"""

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
import threading
import time
import unicodedata
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import Sample, load_samples
from eval.split import clause_key
from luatgt.generation.favorable import _overlap, same_act
from luatgt.generation.generate import SAME_ACT
from luatgt.ingest.extract import Violation
from luatgt.ingest.fetch import utf8_stdio
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel

DEV_RULES = ("point", "clause", "none")
PROMPT_VERSION = "rerank-data-v4"
# wording overlap with a gold record that counts as the same act: reworded
# versions for one vehicle go down to 0.62; across vehicles only a (near) copy,
# as a record's text names no vehicle
SAME_VEHICLE, ANY_VEHICLE = 0.6, 0.9
MAX_LEGAL_WORDS = 40  # production's rewrites: median 34, dates included
COPY_WORDS = 6  # a shorter gold text is too common to call a copy
CHECKED = 10  # passages the second call reads per source
WORKERS = 6  # parallel LLM calls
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
    "Việt Nam. Chỉ trả về một đối tượng JSON với đúng các khóa được yêu cầu; mỗi khóa "
    "là một danh sách chuỗi tiếng Việt.\n"
    "Quy tắc:\n"
    "- Nếu đoạn luật liệt kê nhiều hành vi, mỗi câu chỉ hỏi MỘT hành vi trong đó.\n"
    "- Giữ đủ mọi điều kiện của hành vi được hỏi (mức tốc độ, nồng độ, nơi vi phạm, "
    "loại giấy tờ, không có hay không mang theo). Không thêm ví dụ, địa điểm hay chi "
    "tiết mà đoạn luật không nói.\n"
    "- Người đọc câu phải biết ai vi phạm hoặc loại xe nào, trừ khóa phrase.\n"
    "- Không nêu số điều, khoản, điểm, tên hay số văn bản, mức phạt, ngày tháng."
)
KEYS = {
    "legal": "câu hỏi dùng từ ngữ pháp lý, một câu, tối đa 30 từ, không chép cả đoạn",
    "colloquial": "câu hỏi như nhắn tin hỏi bạn bè: từ ngữ đời thường, ngắn, không "
    "dùng cụm từ hành chính, nhưng vẫn đúng hành vi; không gọi người nghe (bạn ơi), "
    "không nhắc người thân",
    "phrase": "chỉ cụm từ nêu hành vi, không phải câu hỏi, không nêu người vi phạm hay "
    "loại xe, tối đa 15 từ, chỉ dùng ý có trong phần Hành vi",
}
OPENINGS = (  # one per source, so that the questions do not all start the same way
    "mở đầu bằng hành vi, loại xe để sau",
    "kể tình huống của mình rồi mới hỏi",
    "mở đầu bằng loại xe hoặc người vi phạm",
    "hỏi có bị phạt không và phạt nhiêu",
    "viết cộc lốc như gõ vào ô tìm kiếm",
)
CHECK_SYSTEM = (
    "Bạn kiểm tra dữ liệu tra cứu luật giao thông. Với mỗi câu, liệt kê số thứ tự mọi "
    "đoạn quy định ĐÚNG hành vi hoặc nội dung được hỏi, xét cả người vi phạm, loại xe "
    "và mọi điều kiện. Đoạn chỉ gần giống, cho loại xe khác, hoặc thiếu hay thừa điều "
    "kiện thì không tính. Nếu câu mơ hồ và hợp với nhiều đoạn thì liệt kê tất cả. Nếu "
    "không đoạn nào đúng thì để danh sách rỗng. Câu là cụm từ không nêu loại xe thì bỏ "
    "qua loại xe. Chỉ trả về JSON: "
    '{"1": [số đoạn, ...], "2": [...], ...}.'
)
_CITES = re.compile(
    r"\b(?:điều|khoản|điểm) (?:\d|[a-zđ]\b)|nghị định|luật số|\d[\d.]* ?(?:đồng|triệu)",
    re.IGNORECASE,
)
# "hành vi quy định tại khoản 9 mà gây tai nạn": the text alone does not say the act
_POINTS_AWAY = re.compile(
    r"(?:hành vi|vi phạm)[^;.]{0,40}quy định tại (?:các )?(?:điểm|khoản)[^;.]*?"
    r"(?:mà|gây|dẫn)",
    re.IGNORECASE,
)


# --- leakage guard ---------------------------------------------------------


def _nested(a: str, b: str) -> bool:
    """One id is the other, inside it, or holds it."""
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


@cache  # one guard, a few thousand ids, asked again for every question
def _blocks(blocked: frozenset[str], pid: str) -> bool:
    return any(_nested(pid, b) for b in blocked)


@dataclass(frozen=True)
class Guard:
    """Provision ids no training passage may touch."""

    blocked: frozenset[str]

    def allows(self, provision_ids: Sequence[str]) -> bool:
        return not any(_blocks(self.blocked, p) for p in provision_ids)


def make_guard(
    samples: Sequence[Sample], records: Sequence[Violation], dev_rule: str = "point"
) -> Guard:
    """Test gold blocks its whole clause, dev gold as `dev_rule` says; both
    block the same act in other decrees and versions, and copies of its wording
    under any vehicle."""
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
    acts = [r for r in records if r.provision_id in gold]
    for r in records:
        if r.provision_id not in blocked and any(
            _overlap(r.behavior_text, g.behavior_text)
            >= (SAME_VEHICLE if g.vehicle_type == r.vehicle_type else ANY_VEHICLE)
            for g in acts
        ):
            blocked.add(r.provision_id)
    return Guard(frozenset(blocked))


def _plain(text: str) -> str:
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    return " ".join(words)


def drop_copies(
    rows: Sequence["Row"], gold_texts: Collection[str]
) -> tuple[list["Row"], int]:
    """Rows without the passages that hold a gold record's whole wording inside a
    longer text ("Phạt tiền ... đối với hành vi: <gold>"), which word overlap
    misses; a row whose source is one goes. Returns the passages dropped too."""
    gold = [t for t in map(_plain, gold_texts) if len(t.split()) >= COPY_WORDS]
    copies = {
        text
        for text in {c for row in rows for c in row.candidates}
        if any(g in _plain(text) for g in gold)
    }
    out = []
    for row in rows:
        keep = [i for i, c in enumerate(row.candidates) if c not in copies]
        if 0 in keep and len(keep) >= 4:
            out.append(_only(row, keep))
    return out, len(copies)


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
    dated: bool = False  # the question names the day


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
    logits: tuple[float, ...]  # the teacher's, before the sigmoid (MarginMSE)


def _span(*items: Chunk | Violation | None) -> tuple[date, date] | None:
    """First and last day all `items` are valid, up to CURRENT."""
    there = [x for x in items if x is not None]
    ends = [x.valid_to - timedelta(days=1) for x in there if x.valid_to is not None]
    first, last = max(x.valid_from for x in there), min([CURRENT, *ends])
    return (first, last) if first <= last else None


def pick_sources(
    chunks: Sequence[Chunk],
    records: Sequence[Violation],
    guard: Guard,
    plan: Mapping[str, int],
    rng: random.Random,
) -> list[Source]:
    """`plan`: how many per vehicle type, "other" (records with no vehicle) and
    "rule" (chunks of the road laws). One version per provision; a text that
    only points to another Clause is left out."""
    by_pid: dict[str, list[Chunk]] = {}
    for c in chunks:
        for pid in c.provision_ids:
            by_pid.setdefault(pid, []).append(c)
    pools: dict[str, list[tuple[Chunk, Violation | None]]] = {}
    for r in records:
        if not _POINTS_AWAY.search(r.behavior_text):
            pools.setdefault(r.vehicle_type or "other", []).extend(
                (c, r) for c in by_pid.get(r.provision_id, []) if _span(c, r)
            )
    for c in chunks:
        if c.document_id in RULE_LAWS and _valid(c, CURRENT):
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
            first, last = _span(c, record) or (c.valid_from, c.valid_from)
            day = first + timedelta(days=rng.randint(0, (last - first).days))
            out.append(Source(c, record, day, _dated(rng, record, last)))
        print(f"{kind}: {taken} of {len({p[0].provision_ids for p in pool})} usable")
    return out


def _dated(rng: random.Random, record: Violation | None, last: date) -> bool:
    """Whether the question names its day: always for an expired rule, sometimes
    for a current one (a date must not mean "expired"), never for a law's rule."""
    return record is not None and (last < CURRENT or rng.random() < 0.3)


def prompt(source: Source, openings: Sequence[str], n: int) -> list[dict[str, str]]:
    styles = STYLES if source.record else STYLES[:2]
    lines = [f"Đoạn luật:\n{source.chunk.text}"]
    if r := source.record:
        lines.append(f"Hành vi: {r.behavior_text}")
        if name := r.applies_to or VEHICLE_NAMES.get(r.vehicle_type or ""):
            lines.append(f'Người hoặc xe vi phạm, phải nêu trong câu hỏi: "{name}".')
        else:
            lines.append("Nêu người vi phạm đúng như đoạn luật (chủ xe, đơn vị...).")
        lines.append("Hai loại câu hỏi đều hỏi mức xử phạt của hành vi.")
    lines.append(
        f"Trả về JSON, mỗi khóa là danh sách đúng {n} chuỗi"
        + (", khác nhau về cách diễn đạt" if n > 1 else "")
        + ":\n"
        + "\n".join(f'- "{s}": {KEYS[s]}' for s in styles)
        + "\nKiểu mở đầu cho colloquial, lần lượt từng câu: "
        + "; ".join(openings)
        + "."
    )
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "\n\n".join(lines)},
    ]


def _json(reply: str) -> dict[str, Any]:
    try:
        data = json.loads(reply[reply.find("{") : reply.rfind("}") + 1])
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def parse_questions(reply: str, source: Source) -> list[tuple[str, str]]:
    """(style, question) pairs; one that is empty, repeated, cites law, or is a
    legal question as long as the clause itself is left out."""
    data = _json(reply)
    out: list[tuple[str, str]] = []
    for style in STYLES if source.record else STYLES[:2]:
        value = data.get(style)
        for text in value if isinstance(value, list) else [value]:
            if not isinstance(text, str) or _CITES.search(text):
                continue
            text = " ".join(text.split())
            too_long = style == "legal" and len(text.split()) > MAX_LEGAL_WORDS
            if text and not too_long and (style, text) not in out:
                out.append((style, text))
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
    first, rest = row.logits[0], row.logits[1:]
    if sum(s >= first for s in rest) >= 3:
        return None, "source below 3rd"
    keep = [0] + [i for i, s in enumerate(rest, 1) if s < first]
    if len(keep) < 4:
        return None, "under 3 negatives"
    return _only(row, keep), ""


def review_sheet(rows: Sequence[Row], n: int, seed: int) -> str:
    picks = random.Random(seed).sample(list(rows), min(n, len(rows)))
    out = ["# Mẫu dữ liệu train để đọc duyệt", ""]
    for i, r in enumerate(picks, 1):
        order = sorted(
            range(1, len(r.candidates)), key=lambda j: -(r.logits or [0] * 99)[j]
        )
        out += [f"## {i}. [{r.style}] {r.query}", ""]
        for title, k in (("Đoạn đúng", 0), *(("Đoạn sai", j) for j in order[:2])):
            score = f", logit {r.logits[k]:.1f}" if r.logits else ""
            text = r.candidates[k].replace("\n", "\n  > ")
            out.append(f"- **{title}** ({r.candidate_ids[k][0]}, {r.kinds[k]}{score}):")
            out.append(f"  > {text}")
        out += ["- Nhận xét:", ""]
    return "\n".join(out)


class LlmCache:
    """Replies kept one per line, so parallel calls and a killed run lose none."""

    def __init__(self, chat: ChatModel, path: Path, max_cost: float) -> None:
        self.chat, self.path, self.max_cost = chat, path, max_cost
        self.lock = threading.Lock()
        self.replies: dict[str, str] = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").split("\n"):
                if line:
                    self.replies.update([json.loads(line)])

    def ask(self, messages: list[dict[str, str]]) -> str:
        blob = json.dumps([self.chat.name, messages], ensure_ascii=False)
        key = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        if key in self.replies:
            return self.replies[key]
        if (spent := cost(getattr(self.chat, "usage", None) or {})) > self.max_cost:
            raise RuntimeError(f"--max-cost {self.max_cost}: {spent:.3f} USD spent")
        for wait in (15, 30, 60, None):
            try:
                reply = self.chat.chat(messages)
                break
            except Exception as e:  # the SDK's own retries are used up
                if wait is None or type(e).__name__ != "RateLimitError":
                    raise
                time.sleep(wait)
        with self.lock:
            self.replies[key] = reply
            with self.path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps([key, reply], ensure_ascii=False) + "\n")
        return reply

    def ask_all(self, prompts: Sequence[list[dict[str, str]]]) -> list[str]:
        with ThreadPoolExecutor(WORKERS) as pool:
            return list(pool.map(self.ask, prompts))


def draft_rows(
    source: Source,
    questions: Sequence[tuple[str, str]],
    pipeline: Any,
    match: Any,
    guard: Guard,
) -> list[Row]:
    """The questions with their hard negatives, not yet checked or scored."""
    r, day = source.record, source.day
    pid = r.provision_id if r else source.chunk.provision_ids[0]
    vehicle = r.vehicle_type if r else None
    records = [x for x in pipeline.records if _valid(x, day)]
    chunks = [c for c in pipeline.chunks if _valid(c, day)]
    twins: set[str] = set()
    if r:
        for name in VEHICLE_NAMES:
            pool = [x for x in records if x.vehicle_type == name != vehicle]
            if pool and (twin := same_act(r, pool, SAME_ACT)):
                twins.add(twin.provision_id)

    def usable(x: Any) -> bool:
        ids = _ids(x)
        return guard.allows(ids) and not any(_nested(i, pid) for i in ids)

    out = []
    for style, question in questions:
        query = question
        item: Any = source.chunk
        found: Sequence[Any]
        units: Sequence[Any] = chunks
        others: Sequence[Any] = []
        if style == "phrase" and r:
            item = r
            # as the agent's lookup. A phrase names no violator, so the same act
            # fined elsewhere (owners, passengers) answers it too; only points of
            # the source's own Clause may be worded that close
            clause_id = clause_key(pid)
            units = [
                x
                for x in records
                if (vehicle is None or x.vehicle_type in (vehicle, None))
                and _overlap(x.behavior_text, r.behavior_text)
                < (
                    ANY_VEHICLE
                    if clause_key(x.provision_id) == clause_id
                    else SAME_VEHICLE
                )
            ]
            found = [x for x, _ in match(query, units, 20)]
        else:
            if source.dated:
                query = with_date(question, day)
            found = [c for c, _ in pipeline.rank(query, (day, day), vehicle, 30)]
            others = [c for c in chunks if twins & set(c.provision_ids)]
        clause = clause_key(pid)
        near = [x for x in units if clause_key(_ids(x)[0]) == clause and usable(x)]
        chosen = pick_negatives(
            [x for x in found if usable(x)], near, [x for x in others if usable(x)]
        )
        items = [(item, "source"), *chosen]
        out.append(
            Row(
                query,
                style,
                vehicle,
                day.isoformat(),
                pid,
                tuple(_text(x) for x, _ in items),
                tuple(_ids(x) for x, _ in items),
                tuple(kind for _, kind in items),
                (),
            )
        )
    return out


def _text(x: Chunk | Violation) -> str:
    return x.text if isinstance(x, Chunk) else x.behavior_text


def check_prompt(
    source: Source, rows: Sequence[Row], rng: random.Random
) -> tuple[list[dict[str, str]], list[str]]:
    """The second call's prompt and the provision id behind each passage number.
    The source is not marked; a chunk is shown rather than its bare record."""
    source_id = rows[0].provision_id
    shown = {source_id: source.chunk.text}
    for k in range(1, NEGATIVES + 1):
        for row in rows:
            if k >= len(row.candidates):
                continue
            pid, text = row.candidate_ids[k][0], row.candidates[k]
            if row.style == "phrase":  # a bare record: say whose act it is
                name = VEHICLE_NAMES.get(row.vehicle or "", "không nêu loại xe")
                text = f"[{name}] {text}"
                if pid not in shown and len(shown) < CHECKED:
                    shown[pid] = text
            elif pid in shown or len(shown) < CHECKED:
                shown[pid] = text
    ids = list(shown)
    rng.shuffle(ids)
    passages = [f"Đoạn {i}:\n{shown[pid][:900]}" for i, pid in enumerate(ids, 1)]
    asked = [f"{i}. {row.query}" for i, row in enumerate(rows, 1)]
    text = "\n\n".join(passages) + "\n\nCác câu:\n" + "\n".join(asked)
    return [
        {"role": "system", "content": CHECK_SYSTEM},
        {"role": "user", "content": text},
    ], ids


def apply_check(
    rows: Sequence[Row], ids: Sequence[str], reply: str
) -> tuple[list[Row], Counter[str]]:
    """Drop a question whose source was not named, or that fits 2 or more other
    passages; a single other passage named is only taken out of its negatives."""
    data = _json(reply)
    out: list[Row] = []
    why: Counter[str] = Counter()
    for i, row in enumerate(rows, 1):
        value = data.get(str(i))
        numbers = (
            [n for n in value if isinstance(n, int)] if isinstance(value, list) else []
        )
        named = {ids[n - 1] for n in numbers if 1 <= n <= len(ids)}
        if row.provision_id not in named:
            why["dropped: does not match its source"] += 1
            continue
        others = named - {row.provision_id}
        if row.style == "phrase":  # its other-vehicle twins are no candidates
            others &= {c[0] for c in row.candidate_ids}
        if len(others) >= 2:
            why["dropped: fits several passages"] += 1
            continue
        keep = [
            k for k, c in enumerate(row.candidate_ids) if not k or c[0] not in others
        ]
        why["negatives that answer too"] += len(row.candidates) - len(keep)
        out.append(_only(row, keep))
    return out, why


def _only(row: Row, keep: Sequence[int]) -> Row:
    fields = {
        name: tuple(getattr(row, name)[i] for i in keep) if getattr(row, name) else ()
        for name in ("candidates", "candidate_ids", "kinds", "logits")
    }
    return Row(**{**asdict(row), **fields})


def _wordings(source: Source) -> int:
    """Questions per style: most for road users, whose offences people ask about
    and of which the guard leaves few; one for firms, schools and garages."""
    if source.record is None:
        return 2
    return 3 if source.record.vehicle_type else 1


def make_rows(
    sources: Sequence[Source],
    llm: LlmCache,
    pipeline: Any,
    guard: Guard,
    benchmark: Sequence[str],
    gold_texts: Collection[str],
    rng: random.Random,
) -> tuple[list[Row], Counter[str]]:
    from luatgt.agent.backends import MATCH_CACHE, behavior_matcher

    match = behavior_matcher(
        list(pipeline.records), pipeline.dense.embedder, None, MATCH_CACHE
    )
    stats: Counter[str] = Counter()
    wordings = [_wordings(s) for s in sources]
    replies = llm.ask_all(
        [
            prompt(s, rng.sample(OPENINGS, n), n)
            for s, n in zip(sources, wordings, strict=True)
        ]
    )
    drafts: list[tuple[Source, list[Row]]] = []
    for s, n, reply in zip(sources, wordings, replies, strict=True):
        questions = parse_questions(reply, s)
        stats["asked"] += n * (len(STYLES) if s.record else 2)
        fresh = [q for q in questions if not too_close(q[1], benchmark)]
        stats["dropped: unusable reply"] -= len(questions)
        stats["dropped: close to a benchmark question"] += len(questions) - len(fresh)
        if fresh:
            drafts.append((s, draft_rows(s, fresh, pipeline, match, guard)))
    stats["dropped: unusable reply"] += stats["asked"]
    checks = [check_prompt(s, rows, rng) for s, rows in drafts]
    verdicts = llm.ask_all([messages for messages, _ in checks])
    out: list[Row] = []
    seen: set[tuple[str, str]] = set()
    for (_, rows), (_, ids), reply in zip(drafts, checks, verdicts, strict=True):
        kept, why = apply_check(rows, ids, reply)
        stats += why
        for row in kept:
            key = (row.query, row.candidates[0])
            if len(row.candidates) < 4 or key in seen:
                stats["dropped: repeated or under 3 negatives"] += 1
                continue
            seen.add(key)
            out.append(row)
    final, copies = drop_copies(out, gold_texts)
    stats["passages that hold a gold text"] = copies
    stats["dropped: no source or under 3 negatives without them"] = len(out) - len(
        final
    )
    return final, stats


def teach(rows: Sequence[Row], teacher: Any) -> tuple[list[Row], Counter[str]]:
    """The teacher's logits, and its veto (`clean`)."""
    out: list[Row] = []
    stats: Counter[str] = Counter()
    for row in rows:
        p = teacher.score(row.query, row.candidates)
        logits = tuple(math.log(x / (1 - x)) for x in p)
        kept, why = clean(replace(row, logits=logits))
        if kept is None:
            stats[f"dropped by the teacher: {why}"] += 1
        else:
            stats["negatives removed by the teacher"] += len(logits) - len(kept.logits)
            out.append(kept)
    return out, stats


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
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--dev-rule", choices=DEV_RULES, default="point")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--max-cost", type=float, default=0.5)
    p.add_argument("--review", type=int, default=50)
    # bge on this CPU is slow: a full set is scored on the training GPU instead
    p.add_argument("--teach", action="store_true")
    args = p.parse_args(argv)
    plan = parse_plan(args.plan, (*VEHICLE_NAMES, "other", "rule"))
    if (args.out / "rows.jsonl").exists():
        print(f"{args.out}: has rows.jsonl; never overwrite a set", file=sys.stderr)
        return 1

    os.environ.pop("DATABASE_URL", None)  # the local corpus
    from eval.rerank_bench import DATASET, _NoModel
    from eval.run_agent_eval import build_e12
    from eval.run_eval import _corpus_sha256, _dirty, _git
    from luatgt.llm import AzureChat
    from luatgt.retrieval.rerank import CachedReranker

    deployment = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
    if not deployment:
        print("missing AZURE_OPENAI_DRAFT_DEPLOYMENT", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    corpus = Path("data/processed/consolidated")
    violations = Path("data/processed/violations.jsonl")
    samples = load_samples(DATASET)
    pipeline = build_e12(_NoModel(), corpus, violations, "int8").pipeline
    teacher = CachedReranker(pipeline.reranker.inner, args.out / "teacher-cache.json")
    pipeline.reranker = None
    guard = make_guard(samples, pipeline.records, args.dev_rule)
    rng = random.Random(args.seed)
    sources = pick_sources(pipeline.chunks, pipeline.records, guard, plan, rng)
    chat = AzureChat(deployment)
    llm = LlmCache(chat, args.out / "llm-cache.jsonl", args.max_cost)
    benchmark = [s.question for s in samples]
    gold = {
        p
        for s in samples
        if s.split == "test" or args.dev_rule != "none"
        for p in s.gold_provision_ids
    }
    texts = {r.behavior_text for r in pipeline.records if r.provision_id in gold}
    rows, stats = make_rows(sources, llm, pipeline, guard, benchmark, texts, rng)
    if args.teach:
        rows, more = teach(rows, teacher)
        stats += more
    text = "".join(json.dumps(asdict(r), ensure_ascii=False) + "\n" for r in rows)
    (args.out / "rows.jsonl").write_text(text, encoding="utf-8", newline="\n")
    sheet = review_sheet(rows, args.review, args.seed)
    (args.out / "review.md").write_text(sheet, encoding="utf-8", newline="\n")
    usage = dict(getattr(chat, "usage", None) or {})
    record = {
        "prompt_version": PROMPT_VERSION,
        "commit": _git("rev-parse", "HEAD"),
        "dirty": _dirty(),
        "current": CURRENT.isoformat(),
        "dataset_sha256": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
        "corpus_sha256": _corpus_sha256(corpus),
        "violations_sha256": hashlib.sha256(violations.read_bytes()).hexdigest(),
        "rows_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "deployment": deployment,
        "teacher": teacher.name if args.teach else None,
        "dev_rule": args.dev_rule,
        "plan": plan,
        "seed": args.seed,
        "sources": len(sources),
        "rows": len(rows),
        "styles": dict(Counter(r.style for r in rows)),
        "vehicles": dict(Counter(str(r.vehicle) for r in rows)),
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
