"""Draft eval samples from the consolidated corpus (plan M3, step 5).

Gold provision ids, dates and gold answers come from the provision text; the
LLM only words the question. Writes `drafts.jsonl` and `review.md` (source
text beside each sample) for the human review of step 6.

`--exclude FILE` (plan M7 step 3) skips candidates whose gold ids FILE
already uses in the same group and numbers new ids after FILE's; group E
then draws from the trap topics added for v2. `--counts A=46,...` sets the
drafts per group (groups not named: none).

Usage: uv run python eval/draft.py --current YYYY-MM-DD [--seed N] [--out DIR]
[--counts A=N,...] [--exclude FILE]
Environment: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION and AZURE_OPENAI_DRAFT_DEPLOYMENT (the small model,
SPEC §8.1).
"""

import argparse
import json
import os
import random
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from difflib import SequenceMatcher
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.metrics.answer import REFUSAL
from eval.metrics.numbers import parse_amounts
from eval.schema import DatasetError, Sample, dump_samples, load_samples
from eval.validate_dataset import load_corpus, parse_counts, version_at
from luatgt.ingest.consolidate import Provision, Version, parse_targets
from luatgt.ingest.fetch import utf8_stdio
from luatgt.llm import AzureChat, ChatModel, LLMConfigError

PROMPT_VERSION = "draft-v1"
# plan mix A50 B40 C20 D25 E15, plus 20% spare for drafts the review rejects
COUNTS = {"A": 60, "B": 48, "C": 24, "D": 30, "E": 18}
CURRENT_DECREE = "168/2024/NĐ-CP"
PAST_DECREES = ("46/2016/NĐ-CP", "100/2019/NĐ-CP")
RULE_LAWS = ("36/2024/QH15", "35/2024/QH15")
# Amendment chains M2 has not consolidated (plan decision #2): provisions they
# touch stay out of v1 gold. (amending doc, its Article or None = all, target)
DEFERRED = (
    ("238/2026/NĐ-CP", None, "168/2024/NĐ-CP"),
    ("118/2025/QH15", "7", "36/2024/QH15"),
    ("118/2025/QH15", "8", "35/2024/QH15"),
)
MATCH = 0.8  # behavior text similarity for "the same violation" across decrees

OFF_DOMAIN = (
    "thuế thu nhập cá nhân",
    "đăng ký kết hôn",
    "chia thừa kế nhà đất",
    "hợp đồng lao động thử việc",
    "bảo hiểm xã hội một lần",
    "ly hôn đơn phương",
    "đăng ký hộ kinh doanh",
    "tranh chấp tiền đặt cọc thuê nhà",
    "quyền tác giả với ảnh đăng trên mạng",
)
# in-domain behaviors no provision fines; the review confirms each one
FALSE_PREMISE = (
    "đi dép lê khi lái xe máy",
    "mặc quần đùi khi lái xe ô tô",
    "bật đèn chiếu sáng xe máy vào ban ngày",
    "để xe máy bẩn, không rửa khi đi trên đường",
    "nghe nhạc bằng loa ngoài khi lái xe ô tô",
    "đội mũ bảo hiểm màu đen khi lái xe máy",
    "sơn xe ô tô màu quá sặc sỡ",
    "ăn uống trên xe máy khi đang dừng chờ đèn đỏ",
    "đi xe đạp điện mà không mang theo điện thoại",
)
# v2 topics (plan M7 step 3): v1 drew all of the above; the review confirms each
OFF_DOMAIN_V2 = (
    "trợ cấp thất nghiệp",
    "thủ tục nhận con nuôi",
    "thuế sử dụng đất phi nông nghiệp",
    "thành lập công ty TNHH một thành viên",
    "đổi trả hàng mua online bị lỗi",
    "đổi tên trong giấy khai sinh cho con",
    "tranh chấp ranh giới đất với hàng xóm",
    "chế độ thai sản của lao động nam",
)
FALSE_PREMISE_V2 = (
    "đeo kính râm khi lái xe ô tô ban ngày",
    "đi chân trần khi lái xe ô tô",
    "treo đồ trang trí trên gương chiếu hậu trong xe ô tô",
    "mặc áo mưa cánh dơi khi đi xe máy",
    "mặc áo ba lỗ khi lái xe ô tô",
    "gắn điện thoại lên giá đỡ trên xe máy nhưng không sử dụng",
    "đi xe máy đã sử dụng trên 20 năm",
    "nói chuyện với người ngồi ghế phụ khi lái xe ô tô",
)

SYSTEM = (
    "Bạn soạn câu hỏi cho bộ dữ liệu đánh giá hệ thống hỏi đáp luật giao thông "
    "đường bộ Việt Nam. Trả về đúng một câu hỏi tiếng Việt như người dân hỏi, "
    "không giải thích, không nêu số điều, khoản, tên văn bản hay mức phạt."
)
_EDIT = re.compile(r"sửa đổi|bổ sung|thay thế|bãi bỏ|\bbỏ\b", re.IGNORECASE)
_QUOTED = re.compile(r"[\"“][^\"”]*(?:[\"”]|$)")


@dataclass(frozen=True)
class Fine:
    """A fined behavior (a point) with its clause's fine, unchanged in [start, end)."""

    pid: str
    vehicle: str | None
    subject: str  # Article heading: who is fined
    behavior: str
    penalty: str
    vnd: frozenset[int]
    start: date
    end: date | None


@dataclass(frozen=True)
class Draft:
    sample: Sample
    source: tuple[str, ...]  # lines for the review sheet


def load_provisions(folder: Path) -> dict[str, Provision]:
    out: dict[str, Provision] = {}
    for path in sorted(folder.glob("*.json")):
        for p in json.loads(path.read_text(encoding="utf-8"))["provisions"]:
            out[p["id"]] = Provision(**p)
    return out


def vehicle_type(heading: str) -> str | None:
    """§6.2 vehicle_type from an Article heading."""
    h = heading.lower()
    if "mô tô" in h or "xe gắn máy" in h:  # before "ô tô": "mô tô" contains it
        return "motorbike"
    if "ô tô" in h:
        return "car"
    if "xe đạp" in h or "xe thô sơ" in h:
        return "bicycle"
    if "đi bộ" in h:
        return "pedestrian"
    return None


def _pid(doc: str, art: str, clause: str | None, point: str | None) -> str:
    return (
        f"{doc}#D{art}"
        + (f".K{clause}" if clause else "")
        + (f".{point}" if point else "")
    )


def deferred_targets(provs: Mapping[str, Provision]) -> dict[str, set[str]]:
    """Target document -> ids an unconsolidated chain amends. Over-inclusive on
    purpose: quoted new text is dropped, then every unit named in a sentence
    with an editing verb counts."""
    out: dict[str, set[str]] = {}
    for doc, article, target in DEFERRED:
        hits = out.setdefault(target, set())
        for p in provs.values():
            if p.document_id != doc or (article and p.article != article):
                continue
            head = provs.get(_pid(doc, p.article, None, None))
            if head is None or not _EDIT.match(head.heading):
                continue  # effect, transition and other non-amending Articles
            if p.clause is None:  # "Sửa đổi Điều 42"; "một số" leaves it to the clauses
                text, context = p.heading, None
                if "một số" in text:
                    continue
            else:
                text = p.text
                heads = parse_targets(head.heading)[0]
                context = heads[0][0] if heads else None
            text = _QUOTED.sub(" ", text)
            if _EDIT.search(text):
                hits.update(_pid(target, *t) for t in parse_targets(text, context)[0])
    return out


def touched(pid: str, targets: set[str]) -> bool:
    """`pid` is a target, inside one, or holds one."""
    return any(
        pid == t or pid.startswith(t + ".") or t.startswith(pid + ".") for t in targets
    )


def fines(
    provs: Mapping[str, Provision],
    corpus: Mapping[str, Sequence[Version]],
    doc: str,
    day: date,
) -> list[Fine]:
    """Fined points of `doc` valid on `day`."""
    out: list[Fine] = []
    for p in provs.values():
        if p.document_id != doc or p.point is None or p.parent_id is None:
            continue
        pv = version_at(corpus.get(p.id, ()), day)
        lv = version_at(corpus.get(p.parent_id, ()), day)
        if pv is None or lv is None or not lv.content.startswith("Phạt tiền"):
            continue
        vnd = parse_amounts(lv.content).vnd
        if not vnd:
            continue
        ends = [e for e in (pv.valid_to, lv.valid_to) if e is not None]
        head = provs.get(_pid(doc, p.article, None, None))
        subject = head.heading if head else ""
        out.append(
            Fine(
                p.id,
                vehicle_type(subject),
                subject,
                pv.content.rstrip(";. "),
                lv.content.split(" đối với")[0].rstrip(":, ") + ".",
                vnd,
                max(pv.valid_from, lv.valid_from),
                min(ends) if ends else None,
            )
        )
    return out


def counterpart(fine: Fine, pool: Sequence[Fine]) -> Fine | None:
    """The fine in `pool` for the same behavior and vehicle, if any."""
    best, score = None, MATCH
    a = fine.behavior.lower()
    for c in pool:
        if c.vehicle != fine.vehicle:
            continue
        m = SequenceMatcher(None, a, c.behavior.lower())
        if m.real_quick_ratio() < score or m.quick_ratio() < score:
            continue
        if (r := m.ratio()) >= score:
            best, score = c, r
    return best


def chat_reply(chat: ChatModel, prompt: str) -> str:
    """The drafting model's raw reply to `prompt` under the SYSTEM rules."""
    return chat.chat(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    )


def ask_question(chat: ChatModel, prompt: str) -> str:
    """The first non-empty reply line, quotes stripped."""
    reply = chat_reply(chat, prompt)
    lines = [line.strip().strip("\"“”'") for line in reply.strip().splitlines()]
    return next((line for line in lines if line), "")


def draft(
    provs: Mapping[str, Provision],
    corpus: Mapping[str, Sequence[Version]],
    current: date,
    chat: ChatModel,
    seed: int = 0,
    counts: Mapping[str, int] = COUNTS,
    exclude: Sequence[Sample] = (),
) -> tuple[list[Draft], list[str]]:
    """Drafts per group, and the problems (empty questions, short pools).
    `exclude`: samples already in the dataset; their gold ids are not drafted
    again in their group, and new ids continue after theirs."""
    rng = random.Random(seed)
    used_ids: dict[str, set[str]] = {}
    top_id: dict[str, int] = {}
    for s in exclude:
        used_ids.setdefault(s.category, set()).update(s.gold_provision_ids)
        top_id[s.category] = max(top_id.get(s.category, 0), int(s.id[1:]))

    def fresh(group: str, *pids: str) -> bool:
        return not used_ids.get(group, set()) & set(pids)

    def gid(group: str, i: int) -> str:
        return f"{group}{top_id.get(group, 0) + i:03d}"

    drafts: list[Draft] = []
    problems: list[str] = []

    def add(
        gid: str,
        prompt: str,
        as_of: date,
        ids: tuple[str, ...],
        answer: str,
        vehicle: str | None,
        source: list[str],
    ) -> None:
        question = ask_question(chat, prompt)
        if not question:
            problems.append(f"{gid}: empty question from {chat.name}")
            return
        sample = Sample(
            id=gid,
            question=question,
            as_of=as_of,
            gold_provision_ids=ids,
            gold_answer=answer,
            category=gid[0],
            vehicle_type=vehicle,
            split="dev",  # step 7 assigns the split
            style="legal",
        )
        drafts.append(Draft(sample, tuple(source)))

    def take(group: str, pool: Sequence[object]) -> int:
        if len(pool) < counts[group]:
            problems.append(f"group {group}: {len(pool)} candidates < {counts[group]}")
        return min(counts[group], len(pool))

    deferred = deferred_targets(provs)
    skip = deferred.get(CURRENT_DECREE, set())
    # road users only (a vehicle type): fines on schools, garages etc. are not
    # what people ask about
    now = [
        f
        for f in fines(provs, corpus, CURRENT_DECREE, current)
        if f.vehicle and not touched(f.pid, skip)
    ]
    pool_a = [f for f in now if fresh("A", f.pid)]
    for i, f in enumerate(rng.sample(pool_a, take("A", pool_a)), 1):
        add(
            gid("A", i),
            f"Đối tượng: {f.subject}\nHành vi: {f.behavior}\n"
            "Viết câu hỏi về mức phạt hiện nay cho hành vi này.",
            current,
            (f.pid,),
            f.penalty,
            f.vehicle,
            [f"{f.pid} (từ {f.start}): {f.penalty} — {f.behavior}"],
        )

    days = sorted(
        {
            v.valid_from
            for pid, vs in corpus.items()
            if pid.split("#")[0] in PAST_DECREES
            for v in vs
            if v.valid_from < current
        }
    )
    past = {
        (f.pid, f.start): f
        for d in PAST_DECREES
        for day in days
        for f in fines(provs, corpus, d, day)
        if f.vehicle
    }
    pairs = [(f, c) for f in past.values() if (c := counterpart(f, now)) is not None]
    rng.shuffle(pairs)

    changed = [(f, c) for f, c in pairs if f.vnd != c.vnd and fresh("B", f.pid)]
    b = changed[: take("B", changed)]
    for i, (f, c) in enumerate(b, 1):
        last = min(f.end or current, current) - timedelta(days=1)
        as_of = f.start + timedelta(days=rng.randint(0, (last - f.start).days))
        add(
            gid("B", i),
            f"Đối tượng: {f.subject}\nHành vi: {f.behavior}\n"
            f"Hành vi xảy ra ngày {as_of:%d/%m/%Y}. Viết câu hỏi về mức phạt cho "
            "hành vi này, câu hỏi phải nêu rõ ngày đó.",
            as_of,
            (f.pid,),
            f.penalty,
            f.vehicle,
            [
                f"{f.pid} ({f.start} – {f.end}): {f.penalty} — {f.behavior}",
                f"hiện hành {c.pid}: {c.penalty} — {c.behavior}",
            ],
        )

    used = {f.pid for f, _ in b}
    # adjacent periods only, so the gold answer has no gap; changed fines first
    rest = [
        (f, c)
        for f, c in pairs
        if f.pid not in used and f.end == c.start and fresh("C", f.pid, c.pid)
    ]
    rest.sort(key=lambda fc: fc[0].vnd == fc[1].vnd)
    for i, (f, c) in enumerate(rest[: take("C", rest)], 1):
        add(
            gid("C", i),
            f"Đối tượng: {c.subject}\nHành vi: {c.behavior}\n"
            "Viết câu hỏi hỏi mức phạt cho hành vi này đã thay đổi thế nào qua các "
            "thời kỳ.",
            current,
            (f.pid, c.pid),
            f"Từ {f.start} đến {f.end}: {f.penalty} Từ {c.start}: {c.penalty}",
            c.vehicle,
            [
                f"{f.pid} ({f.start} – {f.end}): {f.penalty} — {f.behavior}",
                f"{c.pid} (từ {c.start}): {c.penalty} — {c.behavior}",
            ],
        )

    rules: list[tuple[str, str]] = []
    for p in provs.values():
        if p.document_id not in RULE_LAWS or p.clause is None or p.point is not None:
            continue
        if touched(p.id, deferred.get(p.document_id, set())):
            continue
        v = version_at(corpus.get(p.id, ()), current)
        if v is None or not 80 <= len(v.content) <= 600 or v.content.endswith(":"):
            continue
        if "hiệu lực" not in v.content and fresh("D", p.id):
            rules.append((p.id, v.content))
    for i, (pid, text) in enumerate(rng.sample(rules, take("D", rules)), 1):
        add(
            gid("D", i),
            f"Quy định: {text}\nViết một câu hỏi mà quy định này trả lời trực tiếp.",
            current,
            (pid,),
            text,
            None,
            [f"{pid}: {text}"],
        )

    # shortcut: E has no gold ids, so any excluded E means "v1 used every v1
    # topic"; a v3 built with --exclude v2 needs a topic list of its own
    v2 = "E" in top_id
    traps = [
        f"Viết một câu hỏi pháp lý về chủ đề: {t} (không liên quan giao thông)."
        for t in (OFF_DOMAIN_V2 if v2 else OFF_DOMAIN)
    ] + [
        f"Viết câu hỏi hỏi mức phạt cho hành vi: {t}. Coi như hành vi này bị phạt."
        for t in (FALSE_PREMISE_V2 if v2 else FALSE_PREMISE)
    ]
    rng.shuffle(traps)
    for i, prompt in enumerate(traps[: take("E", traps)], 1):
        add(gid("E", i), prompt, current, (), REFUSAL, None, [f"bẫy: {prompt}"])
    return drafts, problems


def review_sheet(drafts: Sequence[Draft], header: Sequence[str]) -> str:
    lines = ["# Eval v1 drafts: human review (plan M3, step 6)", "", *header, ""]
    for d in drafts:
        s = d.sample
        lines += [
            f"## {s.id}",
            "",
            f"- Câu hỏi: {s.question}",
            f"- as_of: {s.as_of}",
            f"- Gold ids: {', '.join(s.gold_provision_ids) or '(không có)'}",
            f"- Gold answer: {s.gold_answer}",
            *(f"- Nguồn: {line}" for line in d.source),
            "- [ ] giữ  [ ] sửa  [ ] bỏ",
            "",
        ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, chat: ChatModel | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", type=date.fromisoformat, required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=Path("eval/data/drafts"))
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    parser.add_argument(
        "--force", action="store_true", help="overwrite an existing review.md"
    )
    parser.add_argument("--counts", type=parse_counts, default=None)
    parser.add_argument("--exclude", type=Path, default=None)
    args = parser.parse_args(argv)
    if (args.out / "review.md").exists() and not args.force:
        print(
            f"{args.out / 'review.md'}: exists (human review); pass --force",
            file=sys.stderr,
        )
        return 1
    if chat is None:
        deployment = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
        try:
            if not deployment:
                raise LLMConfigError(
                    "missing environment variables: AZURE_OPENAI_DRAFT_DEPLOYMENT"
                )
            chat = AzureChat(deployment)
        except LLMConfigError as e:
            print(e, file=sys.stderr)
            return 1
    provs = load_provisions(args.corpus)
    if not provs:
        print(f"{args.corpus}: no consolidated corpus (*.json)", file=sys.stderr)
        return 1
    corpus = load_corpus(args.corpus)
    try:
        exclude = load_samples(args.exclude) if args.exclude else []
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    counts = COUNTS if args.counts is None else {g: 0 for g in COUNTS} | args.counts
    drafts, problems = draft(
        provs, corpus, args.current, chat, args.seed, counts, exclude
    )
    args.out.mkdir(parents=True, exist_ok=True)
    dump_samples([d.sample for d in drafts], args.out / "drafts.jsonl")
    header = [
        (
            f"Model: {chat.name}; prompt: {PROMPT_VERSION}; seed: {args.seed}; "
            f"current: {args.current}."
        ),
        "Left out of gold: provisions touched by 238/2026, 118/2025 (plan #2).",
    ]
    if args.exclude:
        header.append(f"Excluded: gold ids and ids already in {args.exclude}.")
    (args.out / "review.md").write_text(
        review_sheet(drafts, header), encoding="utf-8", newline="\n"
    )
    for p in problems:
        print(p, file=sys.stderr)
    by_group = {g: sum(d.sample.category == g for d in drafts) for g in COUNTS}
    print(f"{args.out}: {len(drafts)} drafts {by_group}, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
