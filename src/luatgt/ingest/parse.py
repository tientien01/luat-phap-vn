"""Article/Clause/Point state machine (SPEC §5.1, §5.4).

Input is one list of normalized lines per document part. Lines inside an
open quotation (amendment text quoted from another document) never start a
structural unit; they are continuation text of the unit that quotes them.
"""

import re
import sys
from dataclasses import dataclass, field

CHAPTER = re.compile(r"^Chương ([IVXLC]+)$")
SECTION = re.compile(r"^Mục (\d+)$")
ARTICLE = re.compile(r"^Điều (\d+)\.\s*(.*)$")
CLAUSE = re.compile(r"^(\d+)\.\s+(.*)$")
POINT = re.compile(r"^([a-zđ])\)\s*(.*)$")
POINT_ORDER = "abcdđeghiklmnopqrstuvxy"


@dataclass
class Point:
    label: str
    text: str
    # source paragraphs; " ".join(paragraphs) == text. Kept for amendments
    # that name one ("đoạn thứ hai điểm a khoản 3", 238/2026 Art. 17(2)).
    paragraphs: list[str] = field(default_factory=list, compare=False, repr=False)


@dataclass
class Clause:
    number: int
    text: str
    points: list[Point] = field(default_factory=list)
    paragraphs: list[str] = field(default_factory=list, compare=False, repr=False)


@dataclass
class Article:
    number: int
    title: str
    chapter: str | None
    section: str | None
    text: str = ""  # lines before the first clause (or the whole body if none)
    clauses: list[Clause] = field(default_factory=list)


def _is_structural(line: str) -> bool:
    return any(p.match(line) for p in (CHAPTER, SECTION, ARTICLE, CLAUSE, POINT))


_STRAIGHT_OPEN = re.compile(r'(?:^|[\s(])"')


def _quote_delta(line: str) -> int:
    """Opened minus closed quotations on a line. A straight quote opens at line
    start or after a space/parenthesis and closes elsewhere, so a stray closing
    quote in the source (e.g. Decree 238/2026 Art. 8) cannot flip the state."""
    opens = line.count("“") + len(_STRAIGHT_OPEN.findall(line))
    closes = line.count("”") + line.count('"') - len(_STRAIGHT_OPEN.findall(line))
    return opens - closes


def _join(a: str, b: str, sep: str = " ") -> str:
    return f"{a}{sep}{b}" if a else b


def _extend(unit: Point | Clause, line: str, sep: str) -> None:
    """Add a continuation line: a new paragraph, or quoted text (`sep` a
    newline) continuing the last one."""
    unit.text = _join(unit.text, line, sep)
    paras = unit.paragraphs
    if paras and (sep == "\n" or not paras[-1]):
        paras[-1] = _join(paras[-1], line, sep)
    else:
        paras.append(line)


def parse(parts: list[list[str]]) -> list[Article]:
    """Build the Article tree. Lines of the first part before its first
    structural line (title, preamble) are skipped; later parts arrive with the
    Công báo running header already removed (`text.document_lines`), so their
    leading prose continues the open unit."""
    articles: list[Article] = []
    chapter: str | None = None
    section: str | None = None
    heading_title = False  # next plain lines extend a chapter/section title
    article_title = False  # a lowercase line right after "Điều N." wraps its title
    quote_depth = 0
    for n, part in enumerate(parts):
        start = (
            0
            if n
            else next((i for i, ln in enumerate(part) if _is_structural(ln)), len(part))
        )
        for line in part[start:]:
            in_quote = quote_depth > 0
            quote_depth = max(0, quote_depth + _quote_delta(line))
            if not in_quote and _is_structural(line) and not ARTICLE.match(line):
                article_title = False
            if not in_quote:
                if m := CHAPTER.match(line):
                    chapter, section, heading_title = m[1], None, True
                    continue
                if m := SECTION.match(line):
                    section, heading_title = m[1], True
                    continue
                if m := ARTICLE.match(line):
                    articles.append(Article(int(m[1]), m[2], chapter, section))
                    heading_title, article_title = False, True
                    continue
                if articles and (m := CLAUSE.match(line)):
                    articles[-1].clauses.append(Clause(int(m[1]), m[2], [], [m[2]]))
                    continue
                if articles and articles[-1].clauses and (m := POINT.match(line)):
                    articles[-1].clauses[-1].points.append(Point(m[1], m[2], [m[2]]))
                    continue
            if article_title and articles and line[:1].islower():
                articles[-1].title = _join(articles[-1].title, line)
                continue
            article_title = False
            if heading_title:
                # shortcut: chapter/section titles are dropped, only their numbers kept;
                # store titles when chunk headers (§5.2) need them.
                continue
            if not articles:
                continue
            # quoted lines keep their breaks so consolidation can re-parse them
            sep = "\n" if in_quote else " "
            art = articles[-1]
            if not art.clauses:
                art.text = _join(art.text, line, sep)
            elif art.clauses[-1].points:
                _extend(art.clauses[-1].points[-1], line, sep)
            else:
                _extend(art.clauses[-1], line, sep)
    return articles


def check_structure(articles: list[Article], expected: int | None = None) -> list[str]:
    """Structural invariants from SPEC §5.4; one message per violation.
    `expected` is the independently verified Article count (manifest)."""
    problems: list[str] = []
    if not articles:
        problems.append("No articles parsed")
    elif expected is not None and len(articles) != expected:
        problems.append(f"Parsed {len(articles)} articles, expected {expected}")
    if [a.number for a in articles] != list(range(1, len(articles) + 1)):
        problems.append(
            f"Articles not contiguous from 1: {[a.number for a in articles]}"
        )
    for a in articles:
        nums = [c.number for c in a.clauses]
        if nums != list(range(1, len(nums) + 1)):
            problems.append(
                f"Article {a.number}: clauses not contiguous from 1: {nums}"
            )
        for c in a.clauses:
            labels = "".join(p.label for p in c.points)
            if labels != POINT_ORDER[: len(labels)]:
                problems.append(
                    f"Article {a.number} clause {c.number}: points out of order: {labels}"
                )
    return problems


def main() -> int:
    from luatgt.ingest.fetch import load_manifest, utf8_stdio
    from luatgt.ingest.text import document_lines

    utf8_stdio()
    failed = 0
    for doc in load_manifest():
        articles = parse(document_lines(doc))
        problems = check_structure(articles, doc.articles)
        n_cl = sum(len(a.clauses) for a in articles)
        n_pt = sum(len(c.points) for a in articles for c in a.clauses)
        print(
            f"{doc.id}: {len(articles)} articles, {n_cl} clauses, {n_pt} points, {len(problems)} problems"
        )
        for p in problems[:5]:
            print(f"  {p}")
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
