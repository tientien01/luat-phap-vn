"""Provisions and their versions over time (SPEC §4, §6).

A provision is an Article, Clause or Point; its id follows SPEC §6:
`<document id>#D<article>[.K<clause>[.<point>]]`, e.g. `100/2019/NĐ-CP#D6.K5.a`.
"""

import json
import re
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import yaml

from luatgt.ingest.parse import POINT_ORDER, Article, Clause, Point

# (article, clause, point); None = the whole unit above it
Target = tuple[str, str | None, str | None]


@dataclass(frozen=True)
class Provision:
    id: str
    document_id: str
    article: str
    clause: str | None
    point: str | None
    parent_id: str | None
    heading: str  # Article title; empty for clauses and points
    text: str


def provision_id(
    doc_id: str, article: str, clause: str | None = None, point: str | None = None
) -> str:
    pid = f"{doc_id}#D{article}"
    if clause is not None:
        pid += f".K{clause}"
    if point is not None:
        pid += f".{point}"
    return pid


def flatten(doc_id: str, articles: list[Article]) -> list[Provision]:
    """Provisions in reading order: each Article, then its clauses and points."""
    out: list[Provision] = []
    for a in articles:
        art = str(a.number)
        aid = provision_id(doc_id, art)
        out.append(Provision(aid, doc_id, art, None, None, None, a.title, a.text))
        for c in a.clauses:
            cl = str(c.number)
            cid = provision_id(doc_id, art, cl)
            out.append(Provision(cid, doc_id, art, cl, None, aid, "", c.text))
            for p in c.points:
                pid = provision_id(doc_id, art, cl, p.label)
                out.append(Provision(pid, doc_id, art, cl, p.label, cid, "", p.text))
    return out


# --- provision targets ("điểm a, b và c khoản 2; khoản 3 Điều 5") ---

_TOKEN = re.compile(
    r"(?P<kind>[ĐđDd]iều|[Kk]hoản|[Đđ]iểm)\s+(?P<val>này|\d+[a-zđ]?|[a-zđ])(?!\w)"
    # a bare label continues a list: "điểm a, b và c", "Điều 13, 14, 15",
    # "khoản 9, 10"; a space also separates (336/2025 has "điểm a, b, đ đ, e")
    r"|[,\s]\s*(?:và\s+)?(?P<bare>\d+[a-zđ]?|[a-zđ])(?!\w)"
    r"(?!\s*(?:ngày|tháng|năm|giờ|đồng|tuổi|lần|km|mét|%))"  # "Điều 5, 10 ngày"
)
_KIND = {"điều": "Điều", "khoản": "khoản", "điểm": "điểm"}


def parse_targets(text: str, article: str | None = None) -> tuple[list[Target], bool]:
    """Targets named in `text`, in order. Points attach to the next clause and
    clauses to the next Article; `article` resolves "Điều này" and trailing
    units with no Article. Returns (targets, complete); complete is False when
    some unit could not be tied to an Article."""
    done: list[Target] = []
    pend: list[tuple[str | None, str | None]] = []  # (clause, point) awaiting Article
    pts: list[str] = []  # points awaiting a clause
    prev, last_end = "", 0
    for m in _TOKEN.finditer(text):
        kind, val = _KIND.get((m["kind"] or "").lower(), ""), m["val"]
        if m["bare"]:
            # only directly after a unit of the same kind: letters continue
            # points, numbers continue clauses or Articles
            val = m["bare"]
            same = "điểm" if not val[0].isdigit() else prev
            if same != prev or text[last_end : m.start()].strip(" ,"):
                continue
            kind = same
        if kind == "Điều" and val == "này":
            if article is None:
                continue
            val = article
        elif val == "này":
            continue
        prev, last_end = kind, m.end()
        if kind == "điểm":
            pts.append(val)
        elif kind == "khoản":
            pend += [(val, p) for p in pts] if pts else [(val, None)]
            pts = []
        else:
            pend += [(None, p) for p in pts]
            pts = []
            done += [(val, c, p) for c, p in pend] if pend else [(val, None, None)]
            pend = []
    pend += [(None, p) for p in pts]
    if pend and article is not None:
        done += [(article, c, p) for c, p in pend]
        pend = []
    return list(dict.fromkeys(done)), not pend


# --- quoted amendment text ---


def quoted_block(text: str) -> str | None:
    """Inner text of the first top-level quotation (curly quotes nest)."""
    start = text.find("“")
    if start < 0:
        if text.count('"') >= 2:
            return text[text.find('"') + 1 : text.rfind('"')].strip()
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "“":
            depth += 1
        elif text[i] == "”":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i].strip()
    return text[start + 1 :].strip()  # unclosed: rest of the unit


_B_ARTICLE = re.compile(r"^Điều (\d+[a-zđ]?)\.\s*(.*)$")
_B_CLAUSE = re.compile(r"^(\d+[a-zđ]?)\.\s+(.*)$")
_B_POINT = re.compile(r"^([a-zđ]\d*)\)\s*(.*)$")  # "k1)": 238/2026 Art. 12(2)


@dataclass(frozen=True)
class Unit:
    """A provision as quoted in an amending document."""

    id: str
    article: str
    clause: str | None
    point: str | None
    heading: str
    text: str


def block_units(
    doc_id: str, block: str, article: str, clause: str | None = None
) -> list[Unit]:
    """Provisions in a quoted block, numbered within the target's context."""
    rows: list[list[str]] = []  # [article, clause, point, heading, text]
    art, cl = article, clause
    for line in block.split("\n"):
        line = line.strip()
        if m := _B_ARTICLE.match(line):
            art, cl = m[1], None
            rows.append([art, "", "", m[2], ""])
        elif m := _B_CLAUSE.match(line):
            cl = m[1]
            rows.append([art, cl, "", "", m[2]])
        elif m := _B_POINT.match(line):
            rows.append([art, cl or "", m[1], "", m[2]])
        elif rows:
            rows[-1][4] = f"{rows[-1][4]} {line}".strip()
        else:  # bare text: replaces the target's own text
            rows.append([art, cl or "", "", "", line])
    return [
        Unit(
            provision_id(doc_id, a, c or None, p or None), a, c or None, p or None, h, t
        )
        for a, c, p, h, t in rows
    ]


# --- amendment commands ---


@dataclass(frozen=True)
class Command:
    op: str  # 'amend' | 'insert' | 'repeal' | 'phrase'
    targets: tuple[Target, ...]  # amend/repeal/phrase: affected units; insert: anchor
    # amend: '' whole unit | 'intro' (đoạn mở đầu) | 'title' (tên)
    # phrase: the old phrase
    part: str
    block: str  # amend/insert: quoted new text; phrase: the new phrase
    source: str  # provision id of the command in the amending document


@dataclass(frozen=True)
class Unparsed:
    source: str
    text: str
    reason: str


_AMEND = re.compile(
    r"^Sửa đổi(?:, bổ sung)?\s+"
    r"(?P<part>tên\s+|đoạn mở đầu\s+|đoạn đầu\s+|đoạn thứ (?:hai|ba|tư|năm)\s+)?"
    r"(?P<t>.+?)\s+như sau:?$"
)
_ORDINAL = {"hai": 2, "ba": 3, "tư": 4, "năm": 5}
# "Bổ sung điểm n vào sau điểm m khoản 3 Điều 6", "... vào khoản 3 Điều 9"
# (append), "Bổ sung điểm đ khoản 4 Điều 10" (no anchor: the new unit's place)
_INSERT = re.compile(
    r"^Bổ sung\s+(?P<new>.+?)(?:\s+vào(?:\s+(?:sau|trước))?\s+(?P<t>.+?))?\s+như sau:?$"
)
_REPEAL = re.compile(r"^Bãi bỏ\s+(?P<t>.+?)[;.]?$")
_PHRASE = re.compile(r"^(Bổ sung|Thay(?:\s+thế)?|Bỏ)\s+(một số\s+)?(từ|cụm từ)")
_VERB = re.compile(r"^(Sửa đổi|Bổ sung|Bãi bỏ|Thay|Bỏ)\b")  # a command's first word


def parse_command(
    source: str, text: str, article: str | None = None, clause: str | None = None
) -> Command | Unparsed:
    """One amending sentence; `article` and `clause` are those its heading
    names, for targets that omit them ("Sửa đổi, bổ sung điểm m khoản 3 như
    sau:" under "... của Điều 6"; "... điểm đ như sau:" under "... một số
    điểm của khoản 5")."""

    def within(t: str) -> str:
        if clause and not re.search(r"[Kk]hoản|Điều", t):
            return f"{t} khoản {clause}"
        return t

    head = text.split("“", 1)[0].split('"', 1)[0].strip()
    if _PHRASE.match(head):
        return Unparsed(source, text, "phrase-level edit (v1: manual review)")
    if m := _REPEAL.match(head):
        targets, ok = parse_targets(within(m["t"]), article)
        if ok and targets:
            return Command("repeal", tuple(targets), "", "", source)
    elif m := _AMEND.match(head):
        targets, ok = parse_targets(within(m["t"]), article)
        block = quoted_block(text)
        name = (m["part"] or "").strip()
        part = {"tên": "title", "đoạn mở đầu": "intro", "đoạn đầu": "intro"}.get(
            name,
            f"para{_ORDINAL[name.split()[-1]]}" if name.startswith("đoạn thứ") else "",
        )
        if ok and targets and block is not None:
            return Command("amend", tuple(targets), part, block, source)
    elif m := _INSERT.match(head):
        anchor, ok = parse_targets(within(m["t"] or m["new"]), article)
        block = quoted_block(text)
        if ok and anchor and block is not None:
            part = "before" if re.search(r"\bvào\s+trước\b", head) else ""
            return Command("insert", (anchor[0],), part, block, source)
    return Unparsed(source, text, "unrecognized amendment command")


# the second half of "Sửa đổi, bổ sung các khoản 8, 9, 10 và bổ sung khoản 11
# vào sau khoản 10 như sau:" (67/2020 Art. 1 cl. 64(b)); "vào trước" is not
# read here and stays a reported mismatch
_ADDED = re.compile(
    r"[,;]?\s+(?:và\s+)?bổ sung\s+(?P<new>(?:các\s+)?(?:điểm|khoản|Điều)\s.+?)"
    r"\s+vào\s+sau\s+(?P<anchor>.+)$"
)


def parse_compound(
    source: str, text: str, article: str | None = None, clause: str | None = None
) -> list[Command] | Unparsed | None:
    """The amend and the insert of one sentence that amends some units and adds
    others, sharing one quote; None when `text` is no such sentence. The quote
    must restate exactly the named units, else the sentence is `Unparsed`."""
    m = _AMEND.match(text.split("“", 1)[0].strip())
    added = _ADDED.search(m["t"]) if m and not m["part"] else None
    block = quoted_block(text)
    if m is None or added is None or block is None:
        return None

    def targets(t: str, art: str | None, cl: str | None) -> list[Target]:
        if cl and not re.search(r"[Kk]hoản|Điều", t):
            t = f"{t} khoản {cl}"
        found, ok = parse_targets(t, art)
        return found if ok else []

    # the anchor comes last, so it names the Article (and clause) of them all
    anchor = targets(added["anchor"], article, clause)
    if len(anchor) != 1:
        return Unparsed(source, text, "unrecognized amendment command")
    art, cl, point = anchor[0]
    ctx = cl if point else None
    old = targets(m["t"][: added.start()], art, ctx)
    new = targets(added["new"], art, ctx)
    units = block_units("", block, art, ctx)
    named = {_target_id("", t) for t in old + new}
    if (
        not (old and new)
        or not named <= {u.id for u in units}
        or not all(any(_within(u.id, n) for n in named) for u in units)
    ):
        return Unparsed(
            source,
            text,
            f"quoted text does not match targets {sorted(named)}: "
            f"{sorted(u.id for u in units)}",
        )

    def quote(ts: list[Target]) -> str:
        ids = [_target_id("", t) for t in ts]
        return "\n".join(
            _render(u) for u in units if any(_within(u.id, i) for i in ids)
        )

    return [
        Command("amend", tuple(old), "", quote(old), source),
        Command("insert", (anchor[0],), "", quote(new), source),
    ]


_QUOTE_SPLIT = re.compile(r"“([^“”]*)”")
_AT = re.compile(
    r"\btại\s+(.*?)(?:,?\s*(?:và\s+)?(?:bãi bỏ\s+)?cụm từ\s*$|$)", re.DOTALL
)
_LAST_ARTICLE = re.compile(r"Điều (\d+[a-zđ]?)")


def parse_phrases(source: str, text: str) -> list[Command]:
    """Phrase-level edits: "Thay cụm từ “X” bằng cụm từ “Y” tại ...", "Bỏ
    cụm từ “X” [và cụm từ “X2”] tại ..., cụm từ “Z” tại ... Điều 74",
    "Bổ sung cụm từ “Y” vào trước/sau cụm từ “X” tại ...". Targets are read
    outside the quotes; a unit with no Article takes the last one named."""
    parts = _QUOTE_SPLIT.split(text)  # odd indexes are quoted phrases
    outside = " ".join(parts[0::2])
    arts = _LAST_ARTICLE.findall(outside)
    last = arts[-1] if arts else None
    verb = text.lstrip()
    out: list[Command] = []
    pending: list[int] = []  # indexes in `parts` of quoted phrases not yet used
    for i, seg in enumerate(parts):
        if i % 2:
            pending.append(i)
            continue
        m = _AT.search(seg)
        if not (m and pending):
            continue
        targets, ok = parse_targets(m[1].replace("tên ", ""), last)
        if not (ok and targets):
            return []
        if verb.startswith(("Thay", "Bổ sung")):
            # phrases come in pairs, several per sentence (238/2026 Art.
            # 19(8)): "X bằng Y"; "X vào trước/sau Y", where the words between
            # the pair's quotes say before or after
            if len(pending) % 2:
                return []
            edits = []
            for a, b in zip(pending[::2], pending[1::2], strict=True):
                if verb.startswith("Thay"):
                    edits.append((parts[a], parts[b]))
                else:
                    new, anchor = parts[a], parts[b]
                    before = "vào trước" in parts[a + 1]
                    edits.append(
                        (anchor, f"{new} {anchor}" if before else f"{anchor} {new}")
                    )
        else:  # Bỏ / bãi bỏ: each phrase is removed
            edits = [(parts[p], "") for p in pending]
        out += [
            Command("phrase", tuple(targets), old, new, source) for old, new in edits
        ]
        pending = []
    return out if not pending else []


_AMENDED_DOC = re.compile(r"(?:Nghị định|Luật) số (\d+/\d{4}/[A-ZĐ0-9-]+)")
_AMENDED_LAW = re.compile(r"\bcủa (Luật [^;.]+?)\s*$")  # names hold commas
# corpus laws as amending laws name them ("... một số điều của Luật Đường bộ")
LAW_NAMES = {
    "Luật Xử lý vi phạm hành chính": "15/2012/QH13",
    "Luật Trật tự, an toàn giao thông đường bộ": "36/2024/QH15",
    "Luật Đường bộ": "35/2024/QH15",
    "Luật Giao thông đường bộ": "23/2008/QH12",
}


def amended_document(article: Article, default: str | None = None) -> str | None:
    """Id of the document an amending Article changes: the number in its
    title, else a law it names (a name outside `LAW_NAMES` is returned as is,
    so the Article counts as amending a document outside the corpus), else
    `default` (the one document an amending decree changes)."""
    if not article.title.startswith(("Sửa đổi", "Bổ sung", "Bãi bỏ", "Thay thế")):
        return None
    if m := _AMENDED_DOC.search(article.title):
        return m[1]
    if m := _AMENDED_LAW.search(article.title):
        return LAW_NAMES.get(m[1], m[1])
    return default


def _curly(text: str) -> str:
    """Straight quotes as curly ones (238/2026 quotes with `"`)."""
    if "“" in text or '"' not in text:
        return text
    parts = text.split('"')
    return parts[0] + "".join(
        ("“" if i % 2 else "”") + p for i, p in enumerate(parts[1:], 1)
    )


Context = tuple[str | None, str | None]  # (Article, clause) a heading names


def _context(text: str, outer: Context = (None, None)) -> Context:
    """Article and clause a heading names, inside `outer`: "... một số điểm
    của khoản 5" (within Điều 20) → ("20", "5"); "... một số điểm, khoản của
    Điều 6" → ("6", None); several clauses → their Article only."""
    head = _curly(text).split("“", 1)[0]
    targets, _ = parse_targets(head, outer[0])
    if len(pairs := {(a, c) for a, c, _ in targets}) == 1:
        return pairs.pop()
    if len(arts := {a for a, _, _ in targets}) == 1:
        return arts.pop(), None
    return outer


def amendment_commands(
    doc_id: str, article: Article
) -> tuple[list[Command], list[Unparsed]]:
    """Commands in an amending Article. A clause with points and no quote of
    its own is a heading ("Sửa đổi một số điểm của Điều 5 như sau:"); its
    points are the commands. An Article with no clauses is one command: its
    title ("Sửa đổi, bổ sung Điều 42") and the quoted body. A target with no
    Article takes the one its heading names."""
    art = str(article.number)
    title_ctx = _context(article.title)
    units: list[tuple[str, str, Context]] = []
    if not article.clauses:
        body = f" như sau: {article.text}" if article.text else ""
        units.append((provision_id(doc_id, art), article.title + body, (None, None)))
    for c in article.clauses:
        cl = str(c.number)
        unquoted = "“" not in c.text and '"' not in c.text
        if c.points and unquoted and any(_VERB.match(p.text) for p in c.points):
            ctx = _context(c.text, title_ctx)
            units += [
                (provision_id(doc_id, art, cl, p.label), p.text, ctx) for p in c.points
            ]
        elif c.points and unquoted:
            # the points are the new text, its opening quote missing
            # (238/2026 Art. 8 cl. 3: 'c) Điều khiển ... xe ô tô;".')
            body = "\n".join(f"{p.label}) {p.text}" for p in c.points)
            text = f'{c.text} "{body}'
            units.append((provision_id(doc_id, art, cl), text, title_ctx))
        else:
            units.append((provision_id(doc_id, art, cl), c.text, title_ctx))
    cmds: list[Command] = []
    bad: list[Unparsed] = []
    for source, raw, (ctx_art, ctx_cl) in units:
        text = _curly(raw)
        head = text.split("“", 1)[0].strip()
        both = parse_compound(source, text, ctx_art, ctx_cl)
        if isinstance(both, list):
            cmds += both
            continue
        if both is not None:
            bad.append(both)
            continue
        r = (
            None
            if _PHRASE.match(head)
            else parse_command(source, text, ctx_art, ctx_cl)
        )
        if isinstance(r, Unparsed):
            bad.append(r)
            continue
        if r is not None:
            cmds.append(r)
        # phrase edits, alone or after a repeal ("Bãi bỏ điểm b ...; cụm từ
        # “...” quy định tại khoản 3a Điều 74")
        if r is None or (r.op == "repeal" and "cụm từ" in text):
            edits = parse_phrases(source, text)
            cmds += edits
            if not edits:
                bad.append(Unparsed(source, text, "phrase-level edit not parsed"))
    return cmds, bad


# --- effective dates ("có hiệu lực thi hành từ ngày 01 tháng 01 năm 2025") ---

_DATE = r"ngày (?P<d>\d{1,2}) tháng (?P<mo>\d{1,2}) năm (?P<y>\d{4})"
_IN_FORCE = re.compile(r"có hiệu lực(?: thi hành)? (?:kể )?từ " + _DATE)
# "Quy định tại điểm m khoản 3 Điều 6 của Nghị định này có hiệu lực ..." or
# "Điểm a và điểm b khoản 2 Điều 42, Điều 43 của Luật này có hiệu lực ..."
_STAGED = re.compile(
    r"(?:[Qq]uy định tại )?(?P<t>(?:[Đđ]iểm|[Kk]hoản|Điều) [^;.]+?) của "
    r"(?:Nghị định|Luật) này có hiệu lực(?: thi hành)? "
    r"(?:(?:kể )?từ " + _DATE + r"|(?P<other>[^;.]+))"
)
_EXCEPT = re.compile(r"\btrừ\b")
_EXCEPT_CLAUSE = re.compile(
    r"trừ (?:trường hợp )?(?:các )?quy định tại (?:các )?khoản [\d, và]+ Điều này"
)
_EFFECTIVE_TITLE = re.compile(r"[Hh]iệu lực thi hành|Điều khoản thi hành")


def effective_article(articles: list[Article]) -> Article | None:
    """The document's effective-date Article (the last one titled so)."""
    found = [a for a in articles if _EFFECTIVE_TITLE.search(a.title)]
    return found[-1] if found else None


def _date(m: re.Match[str]) -> date:
    return date(int(m["y"]), int(m["mo"]), int(m["d"]))


def effective_dates(
    article: Article,
) -> tuple[date | None, list[tuple[Target, date | None]], list[str]]:
    """(document start, staged provision starts, unparsed staged sentences)
    from an effective-date Article ("Hiệu lực thi hành"). A staged start of
    None means no fixed day (168/2024 Art. 53(2): "theo quy định của pháp luật
    về bảo vệ môi trường"): the provision stays out of dated results."""
    start: date | None = None
    staged: list[tuple[Target, date | None]] = []
    unparsed: list[str] = []
    for t in [article.text] + [c.text for c in article.clauses]:
        for m in _STAGED.finditer(t):
            targets, _ = parse_targets(m["t"])
            if m["other"]:
                unparsed.append(m[0])
            staged += [(tg, None if m["other"] else _date(m)) for tg in targets]
        if start is None and (m2 := _IN_FORCE.search(_STAGED.sub("", t))):
            start = _date(m2)
            # "..., trừ quy định tại khoản 2 Điều này" points at a staged
            # clause read above; any other exception names provisions by
            # topic (15/2012 Art. 141(1): "trừ các quy định liên quan đến ...
            # do Tòa án ... quyết định") and needs a person
            rest = t[m2.end() :]
            if _EXCEPT.search(rest) and not _EXCEPT_CLAUSE.search(rest):
                unparsed.append(t)
    return start, staged, unparsed


# --- versions (SPEC §4.2, §4.3) ---


@dataclass
class Version:
    provision_id: str
    heading: str
    content: str
    valid_from: date
    valid_to: date | None  # exclusive; None = still valid
    amended_by: str | None  # amending provision id that created this version


@dataclass(frozen=True)
class Event:
    """Commands of one amending document that take effect on one date."""

    when: date
    commands: tuple[Command, ...]


@dataclass
class Consolidation:
    provisions: dict[str, Provision]
    versions: list[Version]
    problems: list[Unparsed]  # §5.4 Consolidation check failures
    commands: int = 0  # amendment commands aimed at this document, parsed or not
    # unit inserted "vào trước" an anchor -> that anchor (reading order)
    before: dict[str, str] = field(default_factory=dict)


def _target_id(doc_id: str, t: Target) -> str:
    return provision_id(doc_id, *t)


def _within(pid: str, ancestor: str) -> bool:
    return pid == ancestor or pid.startswith(ancestor + ".")


def _staged_start(
    pid: str, staged: dict[str, date | None], default: date
) -> date | None:
    """Latest staged date set on the provision or one of its ancestors; None
    when one of them has no fixed start."""
    hits = [d for sid, d in staged.items() if pid == sid or pid.startswith(sid + ".")]
    if None in hits:
        return None
    return max((d for d in hits if d is not None), default=default)


def _parent_id(doc_id: str, u: Unit) -> str | None:
    if u.point:
        return provision_id(doc_id, u.article, u.clause)
    return provision_id(doc_id, u.article) if u.clause else None


def consolidate(
    base: list[Provision],
    start: date,
    end: date | None,
    events: list[Event],
    staged: list[tuple[Target, date | None]] = (),  # type: ignore[assignment]
    paragraphs: Mapping[str, list[str]] | None = None,
) -> Consolidation:
    """Versions of every provision of one document: the original text from
    `start` (or its staged date), then each event's commands in date order,
    all closed at `end` (the document's own end of validity). Several edits
    on one day leave only that day's final text. `paragraphs` holds the source
    paragraphs of units that have several, for "đoạn thứ hai" amendments."""
    doc_id = base[0].document_id
    paras_of = {k: list(v) for k, v in (paragraphs or {}).items()}
    provs = {p.id: p for p in base}
    staged_ids = {_target_id(doc_id, t): d for t, d in staged}
    versions: list[Version] = []
    open_: dict[str, Version] = {}
    problems: list[Unparsed] = []
    before: dict[str, str] = {}

    def add(pid: str, heading: str, content: str, when: date, by: str | None) -> None:
        v = Version(pid, heading, content, when, None, by)
        versions.append(v)
        open_[pid] = v

    def close(pid: str, when: date, subtree: bool = True) -> None:
        for k in [
            k for k in open_ if k == pid or (subtree and k.startswith(pid + "."))
        ]:
            open_.pop(k).valid_to = when

    def register(u: Unit) -> None:
        if u.id not in provs:
            provs[u.id] = Provision(
                u.id,
                doc_id,
                u.article,
                u.clause,
                u.point,
                _parent_id(doc_id, u),
                u.heading,
                u.text,
            )

    for p in base:
        if (since := _staged_start(p.id, staged_ids, start)) is not None:
            add(p.id, p.heading, p.text, since, None)

    for ev in sorted(events, key=lambda e: e.when):
        for cmd in ev.commands:
            tids = [_target_id(doc_id, t) for t in cmd.targets]
            if cmd.op != "insert" and (missing := [t for t in tids if t not in open_]):
                # each missing target is a problem; the others still apply
                problems.append(
                    Unparsed(cmd.source, cmd.block, f"target not in force: {missing}")
                )
                tids = [t for t in tids if t in open_]
                if not tids:
                    continue
            a, c, _ = cmd.targets[0]
            if cmd.op == "phrase":
                # the phrase may sit in the target or in one of its units
                exact = re.compile(r"\s+".join(map(re.escape, cmd.part.split())))
                for t in tids:  # a target without the phrase keeps its old text
                    # an exact match first, else one in other case ("trung
                    # ương" for "Trung ương", 238/2026 Art. 19(16))
                    for pat in (exact, re.compile(exact.pattern, re.IGNORECASE)):
                        hits = [
                            k
                            for k in sorted(open_)
                            if _within(k, t) and pat.search(open_[k].content)
                        ]
                        if hits:
                            break
                    if not hits:
                        problems.append(
                            Unparsed(cmd.source, cmd.part, f"phrase not found in {t}")
                        )
                    for k in hits:
                        old = open_[k]
                        new = cmd.block
                        text = pat.sub(lambda _m, new=new: new, old.content)  # type: ignore[misc]
                        text = re.sub(
                            r"\s+([,;.])", r"\1", re.sub(r"\s{2,}", " ", text)
                        )
                        close(k, ev.when, subtree=False)
                        add(k, old.heading, text.strip(), ev.when, cmd.source)
            elif cmd.op == "repeal":
                for t in tids:
                    close(t, ev.when)
            elif cmd.op == "insert":
                if cmd.part == "before" and tids[0] not in open_:
                    problems.append(
                        Unparsed(
                            cmd.source, cmd.block, f"anchor not in force: {tids[0]}"
                        )
                    )
                    continue
                units = block_units(doc_id, cmd.block, a, c)
                if clash := [u.id for u in units if u.id in open_]:
                    problems.append(
                        Unparsed(
                            cmd.source, cmd.block, f"inserted unit exists: {clash}"
                        )
                    )
                    continue
                new_ids = {u.id for u in units}
                if orphans := [
                    u.id
                    for u in units
                    if (pid := _parent_id(doc_id, u)) is not None
                    and pid not in open_
                    and pid not in new_ids
                ]:
                    problems.append(
                        Unparsed(
                            cmd.source, cmd.block, f"parent not in force: {orphans}"
                        )
                    )
                    continue
                for u in units:
                    register(u)
                    add(u.id, u.heading, u.text, ev.when, cmd.source)
                if cmd.part == "before" and units:
                    before[units[0].id] = tids[0]
            elif cmd.part.startswith("para"):  # "đoạn thứ hai": one paragraph
                n = int(cmd.part[4:])
                paras = paras_of.get(tids[0], [])
                old = open_[tids[0]]
                # paragraph numbers hold only while the text is still the one
                # the paragraphs were read from
                if len(tids) > 1 or len(paras) < n or " ".join(paras) != old.content:
                    problems.append(
                        Unparsed(
                            cmd.source, cmd.block, f"paragraph {n} unknown in {tids}"
                        )
                    )
                    continue
                paras[n - 1] = cmd.block.strip()
                close(tids[0], ev.when, subtree=False)
                add(tids[0], old.heading, " ".join(paras), ev.when, cmd.source)
            elif cmd.part:  # intro or title: replace the unit's own text only
                [t] = tids
                old = open_[t]
                first = block_units(doc_id, cmd.block, a, c)[0]
                close(t, ev.when, subtree=False)
                if cmd.part == "title" and c is None:
                    title = first.heading or first.text
                    add(t, title, old.content, ev.when, cmd.source)
                else:
                    add(t, old.heading, first.text, ev.when, cmd.source)
            else:
                units = block_units(doc_id, cmd.block, a, c)
                # The quoted text must restate exactly the targeted units; a
                # mismatch (e.g. "Sửa đổi l khoản 5" missing "điểm" in 123/2021)
                # would otherwise replace a whole clause.
                ids = {u.id for u in units}
                outside = [
                    u.id for u in units if not any(_within(u.id, t) for t in tids)
                ]
                if not set(tids) <= ids or outside:
                    problems.append(
                        Unparsed(
                            cmd.source,
                            cmd.block,
                            f"quoted text does not match targets {tids}: {sorted(ids)}",
                        )
                    )
                    continue
                for t in tids:
                    close(t, ev.when)
                for u in units:
                    register(u)
                    add(u.id, u.heading, u.text, ev.when, cmd.source)
    for pid in list(open_):
        if end is not None:
            close(pid, end, subtree=False)
    # drop versions never in force: replaced the day they began, or staged
    # to start after the document's end
    versions = [v for v in versions if v.valid_to is None or v.valid_from < v.valid_to]
    return Consolidation(provs, versions, problems, before=before)


def as_of(cons: Consolidation, pid: str, when: date) -> Version | None:
    """The version valid on `when` (SPEC §4.2): valid_from ≤ when < valid_to."""
    hits = [
        v
        for v in cons.versions
        if v.provision_id == pid
        and v.valid_from <= when
        and (v.valid_to is None or when < v.valid_to)
    ]
    assert len(hits) <= 1, f"{pid}: {len(hits)} versions valid on {when}"
    return hits[0] if hits else None


_BLOCK_STAGED = re.compile(
    r"(?P<t>.*?) của Nghị định này có hiệu lực(?: thi hành)? (?:kể )?từ " + _DATE
)


def _block_staged(
    doc_id: str, cmds: list[Command], effective: str | None
) -> dict[str, date]:
    """Staged dates an amendment writes into the amended decree's own
    effective-date Article `effective` (238/2026 adds 168/2024 Art. 53(3),
    (4): "... tại điểm l khoản 5 Điều 20 ... của Nghị định này có hiệu lực
    thi hành từ ngày 01 tháng 01 năm 2028"), by provision id of the amended
    decree. Quoted units elsewhere move nothing."""
    out: dict[str, date] = {}
    for c in cmds:
        if c.op not in ("amend", "insert") or not c.block or effective is None:
            continue
        a, cl, _ = c.targets[0]
        for u in block_units(doc_id, c.block, a, cl):
            if u.article != effective:
                continue
            if m := _BLOCK_STAGED.search(f"{u.heading} {u.text}"):
                targets, _ = parse_targets(m["t"])
                out |= {_target_id(doc_id, t): _date(m) for t in targets}
    return out


def _render(u: Unit) -> str:
    """A quoted unit as it reads in an amending text."""
    if u.point:
        return f"{u.point}) {u.text}"
    if u.clause:
        return f"{u.clause}. {u.text}"
    return f"Điều {u.article}. {u.heading}" + (f"\n{u.text}" if u.text else "")


def _split_by_date(
    doc_id: str, c: Command, later: Mapping[str, date], default: date | None
) -> list[tuple[date | None, Command]] | None:
    """`c` once per start date of the units it writes (a unit under a staged
    target starts then, others on `default`); None when the units cannot be
    split into commands of their own (an intro/title edit, or an amended
    target holding units of several dates)."""

    def start(uid: str) -> date | None:
        hits = [k for k in later if _within(uid, k)]
        return later[max(hits, key=len)] if hits else default

    if c.op not in ("amend", "insert") or not c.block:
        return [(default, c)]
    a, cl, _ = c.targets[0]
    groups: dict[date | None, list[Unit]] = {}
    for u in block_units(doc_id, c.block, a, cl):
        groups.setdefault(start(u.id), []).append(u)
    if len(groups) <= 1:
        return [(next(iter(groups), default), c)]
    if c.part:
        return None
    out: list[tuple[date | None, Command]] = []
    for n, (when, units) in enumerate(groups.items()):
        block = "\n".join(_render(u) for u in units)
        if c.op == "insert":
            # the first group keeps the command's anchor; a later one is
            # placed under the parent of its first unit (point b of new cl. 9a)
            first = units[0]
            anchor = (
                c.targets[0]
                if n == 0
                else (first.article, first.clause if first.point else None, None)
            )
            out.append((when, Command("insert", (anchor,), "", block, c.source)))
            continue
        ids = {u.id for u in units}
        targets = tuple(t for t in c.targets if _target_id(doc_id, t) in ids)
        if len(targets) != len(units):
            return None
        out.append((when, Command("amend", targets, "", block, c.source)))
    return out


def _paragraphs(doc_id: str, articles: list[Article]) -> dict[str, list[str]]:
    """Source paragraphs of the clauses and points that have several."""
    out: dict[str, list[str]] = {}
    for a in articles:
        for c in a.clauses:
            units: list[tuple[str, Clause | Point]] = [
                (provision_id(doc_id, str(a.number), str(c.number)), c)
            ]
            units += [
                (provision_id(doc_id, str(a.number), str(c.number), p.label), p)
                for p in c.points
            ]
            out |= {pid: u.paragraphs for pid, u in units if len(u.paragraphs) > 1}
    return out


def run(
    parsed: dict[str, list[Article]],
    ends: dict[str, date | None],
    sources_only: frozenset[str] = frozenset(),
    amends: Mapping[str, str] | None = None,
) -> tuple[dict[str, Consolidation], list[Unparsed]]:
    """Consolidate every document in `parsed` with the amendments found in all
    of them. Returns per-document results and the commands that could not be
    parsed (phrase-level edits, unknown forms, unparsed staged dates).
    `amends` maps an amending decree to the one document it changes when its
    Article titles do not name it (manifest `amends`)."""
    amends = amends or {}
    starts: dict[str, date] = {}
    staged: dict[str, list[tuple[Target, date | None]]] = {}
    unparsed: list[Unparsed] = []
    for doc_id, arts in parsed.items():
        eff = effective_article(arts)
        start, st, odd = effective_dates(eff) if eff else (None, [], [])
        if start is None:
            unparsed.append(Unparsed(doc_id, "", "no effective date found"))
            continue
        starts[doc_id], staged[doc_id] = start, st
        unparsed += [Unparsed(doc_id, s, "staged date not a fixed day") for s in odd]
    events: dict[str, list[Event]] = {}
    skipped: dict[str, list[Unparsed]] = {}  # commands not parsed, by target
    counts: dict[str, int] = {}
    for doc_id, arts in parsed.items():
        if doc_id not in starts:
            continue
        own = {_target_id(doc_id, t): d for t, d in staged[doc_id]}
        found: list[tuple[str, list[Command]]] = []
        for a in arts:
            target = amended_document(a, amends.get(doc_id))
            if target not in parsed:
                continue  # amends a document outside the corpus
            cmds, bad = amendment_commands(doc_id, a)
            skipped.setdefault(target, []).extend(bad)
            # one amending sentence = one command, however many edits it holds
            counts[target] = counts.get(target, 0) + len(
                {c.source for c in cmds} | {b.source for b in bad}
            )
            found.append((target, cmds))
        for target, cmds in found:
            eff = effective_article(parsed[target])
            later = _block_staged(
                target,
                [c for t, cs in found if t == target for c in cs],
                str(eff.number) if eff else None,
            )
            by_date: dict[date, list[Command]] = {}
            for c in cmds:
                default = _staged_start(c.source, own, starts[doc_id])
                parts = _split_by_date(target, c, later, default)
                if parts is None:  # several start dates, not splittable
                    skipped[target].append(
                        Unparsed(c.source, c.block, "partly staged amendment")
                    )
                    parts = [(default, c)]
                for when, part in parts:
                    if when is None:
                        skipped[target].append(
                            Unparsed(
                                c.source, c.block, "amendment has no fixed start date"
                            )
                        )
                    else:
                        by_date.setdefault(when, []).append(part)
            events.setdefault(target, []).extend(
                Event(d, tuple(cs)) for d, cs in by_date.items()
            )
    out = {
        doc_id: consolidate(
            # Articles amending documents outside the corpus (123/2021 on
            # maritime decrees, 118/2025 on other laws) are out of scope §3.1
            flatten(
                doc_id,
                [
                    a
                    for a in arts
                    if amended_document(a, amends.get(doc_id)) in (None, *parsed)
                ],
            ),
            starts[doc_id],
            ends.get(doc_id),
            events.get(doc_id, []),
            staged[doc_id],
            _paragraphs(doc_id, arts),
        )
        for doc_id, arts in parsed.items()
        if doc_id in starts and doc_id not in sources_only  # amendments-only docs
    }
    for doc_id, cons in out.items():
        cons.problems = skipped.get(doc_id, []) + cons.problems
        cons.commands = counts.get(doc_id, 0)
    return out, unparsed


OUT = Path("data/processed/consolidated")
# failures a person reviewed and accepted, each with why
ACCEPTED = Path("data/accepted_problems.yaml")

Accepted = Mapping[tuple[str, str], frozenset[str]]  # (document, command) -> failures


class AcceptedError(ValueError):
    """The list of accepted failures is malformed; the message names the entry."""


def load_accepted(path: Path) -> dict[tuple[str, str], frozenset[str]]:
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise AcceptedError(f"{path}: expected a list of entries")
    out: dict[tuple[str, str], frozenset[str]] = {}
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise AcceptedError(f"{path}: entry {n} is not a mapping")
        texts = [row.get(k) for k in ("document", "command", "why")]
        if not all(isinstance(t, str) and t.strip() for t in texts):
            raise AcceptedError(f"{path}: entry {n} needs document, command and why")
        failures = row.get("failures")
        if (
            not isinstance(failures, list)
            or not failures
            or not all(isinstance(f, str) for f in failures)
        ):
            raise AcceptedError(f"{path}: entry {n} needs a list of failures")
        key = (row["document"], row["command"])
        if key in out:
            raise AcceptedError(f"{path}: entry {n} repeats {key}")
        out[key] = frozenset(failures)
    return out


def unreviewed_problems(
    results: Mapping[str, Consolidation], unparsed: list[Unparsed], accepted: Accepted
) -> list[str]:
    """One message per failure nobody accepted, and per accepted failure that
    is gone (kept, it would hide the same failure coming back). A failure is
    "reason | text" and must match exactly: the reason alone is shared by
    every unread date of a document and every phrase edit of a target."""
    items = [(u.source.split("#")[0], u) for u in unparsed]
    items += [(doc_id, p) for doc_id, cons in results.items() for p in cons.problems]
    found = dict.fromkeys(
        (d, u.source, f"{u.reason} | {' '.join(u.text.split())}") for d, u in items
    )
    known = {(d, c, f) for (d, c), failures in accepted.items() for f in failures}
    return [
        f"not applied to {d}: {c}: {f}" for d, c, f in found if (d, c, f) not in known
    ] + [
        f"accepted for {d} but no longer fails: {c}: {f}"
        for d, c, f in sorted(known - found.keys())
    ]


def doc_slug(doc_id: str) -> str:
    """ASCII file name for a document id, as in the manifest: 100-2019-ND-CP."""
    return re.sub(r"[^A-Za-z0-9]+", "-", doc_id.replace("Đ", "D")).strip("-")


def main() -> int:
    from luatgt.ingest.fetch import load_manifest, utf8_stdio
    from luatgt.ingest.parse import parse
    from luatgt.ingest.text import document_lines

    utf8_stdio()
    docs = load_manifest()
    parsed = {d.id: parse(document_lines(d)) for d in docs}
    results, unparsed = run(
        parsed,
        {d.id: d.effective_to for d in docs},
        frozenset(d.id for d in docs if d.role == "amendments-only"),
        {d.id: d.amends for d in docs if d.amends},
    )
    try:
        messages = unreviewed_problems(results, unparsed, load_accepted(ACCEPTED))
    except (OSError, yaml.YAMLError, AcceptedError) as e:
        print(e, file=sys.stderr)
        return 1
    if messages:
        print("\n".join(messages), file=sys.stderr)
        print(
            f"{len(messages)} unreviewed failures (SPEC §5.4); nothing written to "
            f"{OUT}. Fix the parser, or review each one and update {ACCEPTED}",
            file=sys.stderr,
        )
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    for doc_id, cons in results.items():
        path = OUT / (doc_slug(doc_id) + ".json")
        payload = {
            "document_id": doc_id,
            "provisions": [  # reading order: chunks read their bodies in it
                asdict(p)
                for p in sorted(
                    cons.provisions.values(), key=lambda p: _reading_order(cons, p)
                )
            ],
            "versions": [asdict(v) for v in cons.versions],
            "problems": [asdict(p) for p in cons.problems],
        }
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=1, default=str),
            encoding="utf-8",
        )
        amended = sum(v.amended_by is not None for v in cons.versions)
        print(
            f"{doc_id}: {len(cons.provisions)} provisions, {len(cons.versions)} "
            f"versions ({amended} from amendments), {len(cons.problems)} problems"
        )
    print(f"unparsed effective dates (accepted): {len(unparsed)}")
    return 0


def _order(
    p: Provision,
) -> tuple[tuple[int, str], tuple[int, str], tuple[int, int]]:
    """Legal reading order: 4 < 4a < 5; points a < b < ... < đ < e, k < k1 < l."""

    def num(label: str | None) -> tuple[int, str]:
        if label is None:
            return (-1, "")
        m = re.match(r"(\d+)(.*)", label)
        return (int(m[1]), m[2]) if m else (10**6, label)

    pt = (-1, 0)
    if p.point is not None:
        letter, digits = p.point[0], p.point[1:]
        pt = (POINT_ORDER.find(letter), int(digits) if digits.isdigit() else 0)
    return num(p.article), num(p.clause), pt


def _reading_order(cons: Consolidation, p: Provision) -> tuple[object, ...]:
    """`_order`, except that a unit inserted "vào trước" an anchor (and its
    own units) sorts just before that anchor: 238/2026 adds cl. 1a before
    cl. 1 of 168/2024 Art. 6."""
    for new, anchor in cons.before.items():
        if (p.id == new or p.id.startswith(new + ".")) and anchor in cons.provisions:
            return (*_order(cons.provisions[anchor]), 0, *_order(p))
    return (*_order(p), 1, *_order(p))


def article_text(cons: Consolidation, article_id: str, when: date) -> str | None:
    """Consolidated text of one Article on `when`, or None if nothing in it is
    in force. Units staged earlier than their Article (35/2024 Art. 42(2)(a,b)
    from 2024-10-01) show under the Article's title alone."""
    head = as_of(cons, article_id, when)
    body: list[str] = []
    subtree = [p for k, p in cons.provisions.items() if k.startswith(article_id + ".")]
    for p in sorted(subtree, key=lambda p: _reading_order(cons, p)):
        if v := as_of(cons, p.id, when):
            label = f"{p.point})" if p.point else f"{p.clause}."
            body.append(f"{label} {v.content}")
    if head is None and not body:
        return None
    prov = cons.provisions[article_id]
    title = head.heading if head else prov.heading
    lines = [f"Điều {prov.article}. {title}".strip()]
    if head and head.content:
        lines.append(head.content)
    return "\n".join(lines + body)


if __name__ == "__main__":
    sys.exit(main())
