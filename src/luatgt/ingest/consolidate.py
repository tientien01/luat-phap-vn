"""Provisions and their versions over time (SPEC §4, §6).

A provision is an Article, Clause or Point; its id follows SPEC §6:
`<document id>#D<article>[.K<clause>[.<point>]]`, e.g. `100/2019/NĐ-CP#D6.K5.a`.
"""

import re
from dataclasses import dataclass
from datetime import date

from luatgt.ingest.parse import Article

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
    r"|(?:,|\bvà)\s+(?P<bare>[a-zđ])(?!\w)"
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
            # "điểm a, b" only: a bare letter directly after a point
            if prev != "điểm" or text[last_end : m.start()].strip(" ,"):
                continue
            kind, val = "điểm", m["bare"]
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
    return done, not pend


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
_B_POINT = re.compile(r"^([a-zđ])\)\s*(.*)$")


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
    op: str  # 'amend' | 'insert' | 'repeal'
    targets: tuple[Target, ...]  # amend/repeal: affected units; insert: anchor
    part: str  # '' whole unit | 'intro' (đoạn mở đầu) | 'title' (tên)
    block: str  # quoted new text; empty for repeal
    source: str  # provision id of the command in the amending document


@dataclass(frozen=True)
class Unparsed:
    source: str
    text: str
    reason: str


_AMEND = re.compile(
    r"^Sửa đổi(?:, bổ sung)?\s+(?P<part>tên\s+|đoạn mở đầu\s+|đoạn đầu\s+)?"
    r"(?P<t>.+?)\s+như sau:?$"
)
# "Bổ sung điểm n vào sau điểm m khoản 3 Điều 6", "... vào khoản 3 Điều 9"
# (append), "Bổ sung điểm đ khoản 4 Điều 10" (no anchor: the new unit's place)
_INSERT = re.compile(
    r"^Bổ sung\s+(?P<new>.+?)(?:\s+vào(?: sau)?\s+(?P<t>.+?))?\s+như sau:?$"
)
_REPEAL = re.compile(r"^Bãi bỏ\s+(?P<t>.+?)[;.]?$")
_PHRASE = re.compile(r"^(Bổ sung|Thay|Bỏ)\s+(một số\s+)?(từ|cụm từ)")


def parse_command(source: str, text: str) -> Command | Unparsed:
    head = text.split("“", 1)[0].split('"', 1)[0].strip()
    if _PHRASE.match(head):
        return Unparsed(source, text, "phrase-level edit (v1: manual review)")
    if m := _REPEAL.match(head):
        targets, ok = parse_targets(m["t"])
        if ok and targets:
            return Command("repeal", tuple(targets), "", "", source)
    elif m := _AMEND.match(head):
        targets, ok = parse_targets(m["t"])
        block = quoted_block(text)
        part = {"tên": "title", "đoạn mở đầu": "intro", "đoạn đầu": "intro"}.get(
            (m["part"] or "").strip(), ""
        )
        if ok and targets and block is not None:
            return Command("amend", tuple(targets), part, block, source)
    elif m := _INSERT.match(head):
        anchor, ok = parse_targets(m["t"] or m["new"])
        block = quoted_block(text)
        if ok and anchor and block is not None:
            return Command("insert", (anchor[0],), "", block, source)
    return Unparsed(source, text, "unrecognized amendment command")


_AMENDED_DOC = re.compile(r"(?:Nghị định|Luật) số (\d+/\d{4}/[A-ZĐ0-9-]+)")


def amended_document(article: Article) -> str | None:
    """Id of the document an amending Article changes (first one in its title)."""
    if not article.title.startswith(("Sửa đổi", "Bãi bỏ")):
        return None
    m = _AMENDED_DOC.search(article.title)
    return m[1] if m else None


def amendment_commands(
    doc_id: str, article: Article
) -> tuple[list[Command], list[Unparsed]]:
    """Commands in an amending Article. A clause with points and no quote of
    its own is a heading ("Sửa đổi một số điểm của Điều 5 như sau:"); its
    points are the commands."""
    art = str(article.number)
    units: list[tuple[str, str]] = []
    for c in article.clauses:
        cl = str(c.number)
        if c.points and "“" not in c.text and '"' not in c.text:
            units += [
                (provision_id(doc_id, art, cl, p.label), p.text) for p in c.points
            ]
        else:
            units.append((provision_id(doc_id, art, cl), c.text))
    cmds: list[Command] = []
    bad: list[Unparsed] = []
    for source, text in units:
        r = parse_command(source, text)
        if isinstance(r, Command):
            cmds.append(r)
        else:
            bad.append(r)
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
_EFFECTIVE_TITLE = re.compile(r"[Hh]iệu lực thi hành|Điều khoản thi hành")


def effective_article(articles: list[Article]) -> Article | None:
    """The document's effective-date Article (the last one titled so)."""
    found = [a for a in articles if _EFFECTIVE_TITLE.search(a.title)]
    return found[-1] if found else None


def _date(m: re.Match[str]) -> date:
    return date(int(m["y"]), int(m["mo"]), int(m["d"]))


def effective_dates(
    article: Article,
) -> tuple[date | None, list[tuple[Target, date]], list[str]]:
    """(document start, staged provision starts, unparsed staged sentences)
    from an effective-date Article ("Hiệu lực thi hành")."""
    start: date | None = None
    staged: list[tuple[Target, date]] = []
    unparsed: list[str] = []
    for t in [article.text] + [c.text for c in article.clauses]:
        for m in _STAGED.finditer(t):
            targets, _ = parse_targets(m["t"])
            if m["other"]:
                unparsed.append(m[0])
            else:
                staged += [(tg, _date(m)) for tg in targets]
        if start is None and (m2 := _IN_FORCE.search(_STAGED.sub("", t))):
            start = _date(m2)
    return start, staged, unparsed
