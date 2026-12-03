"""Manifest-driven corpus check (SPEC §3.2): every listed file exists and matches its hash.

Never discovers URLs. Re-downloading listed URLs is deferred (optional in §3.2).
"""

import hashlib
import io
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

MANIFEST = Path("data/sources.yaml")
_SHA256 = re.compile(r"[0-9a-f]{64}")


def utf8_stdio() -> None:
    """CLI output is Vietnamese; Windows consoles and pipes default to cp1252."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")


class ManifestError(ValueError):
    """The manifest is malformed; the message names the bad entry."""


@dataclass(frozen=True)
class SourceFile:
    path: Path
    sha256: str


@dataclass(frozen=True)
class Document:
    id: str
    source_url: str
    files: tuple[SourceFile, ...]
    downloaded_at: date
    verified_validity_from: str | None
    articles: int | None = None  # verified Article count, checked by the parser
    # exclusive end of the whole document, when set by a document outside the
    # corpus (e.g. 100/2019 fully repealed by 81/2026); SPEC §3.1
    effective_to: date | None = None
    # "corpus" (answers come from it) or "amendments-only" (only its commands
    # on corpus documents are used, e.g. 336/2025 Art. 25 repeals in 100/2019)
    role: str = "corpus"
    # the one document an amending decree changes when its Article titles do
    # not name it (238/2026 titles say "... của Điều 6", not the decree)
    amends: str | None = None


def load_manifest(path: Path = MANIFEST) -> list[Document]:
    """Parse and validate the manifest; raise ManifestError naming the bad entry."""
    entries = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ManifestError(f"{path}: expected a list of documents")
    docs: list[Document] = []
    for i, entry in enumerate(entries):
        where = f"{path}: entry {i} ({entry.get('id', '?') if isinstance(entry, dict) else '?'})"
        try:
            files = entry["files"]
            if not isinstance(files, list) or not files:
                raise ManifestError(f"{where}: files must be a non-empty list")
            doc = Document(
                id=str(entry["id"]),
                source_url=str(entry["source_url"]),
                files=tuple(
                    SourceFile(Path(f["path"]), str(f["sha256"])) for f in files
                ),
                downloaded_at=entry["downloaded_at"],
                verified_validity_from=entry["verified_validity_from"],
                articles=entry.get("articles"),
                effective_to=entry.get("effective_to"),
                role=entry.get("role", "corpus"),
                amends=entry.get("amends"),
            )
        except (KeyError, TypeError) as e:
            raise ManifestError(f"{where}: missing or malformed field {e}") from e
        if doc.articles is not None and (
            not isinstance(doc.articles, int) or doc.articles < 1
        ):
            raise ManifestError(f"{where}: articles must be a positive integer")
        if not isinstance(doc.downloaded_at, date):
            raise ManifestError(f"{where}: downloaded_at must be a YYYY-MM-DD date")
        if doc.effective_to is not None and not isinstance(doc.effective_to, date):
            raise ManifestError(f"{where}: effective_to must be a YYYY-MM-DD date")
        if doc.role not in ("corpus", "amendments-only"):
            raise ManifestError(f"{where}: role must be corpus or amendments-only")
        for f in doc.files:
            if not _SHA256.fullmatch(f.sha256):
                raise ManifestError(
                    f"{where}: {f.path} sha256 must be 64 lowercase hex chars"
                )
        if any(d.id == doc.id for d in docs):
            raise ManifestError(f"{where}: duplicate id")
        docs.append(doc)
    ids = {d.id for d in docs}
    for d in docs:
        if d.amends is not None and (
            not isinstance(d.amends, str) or d.amends not in ids or d.amends == d.id
        ):
            raise ManifestError(
                f"{path}: {d.id}: amends {d.amends!r} is not another manifest id"
            )
    return docs


def verify(docs: list[Document], root: Path = Path()) -> list[str]:
    """Return one problem per missing or mismatched file; empty means the corpus is intact."""
    problems: list[str] = []
    for doc in docs:
        for f in doc.files:
            p = root / f.path
            if not p.is_file():
                problems.append(
                    f"{doc.id}: missing {f.path} (download it from {doc.source_url})"
                )
                continue
            with p.open("rb") as fh:
                actual = hashlib.file_digest(fh, "sha256").hexdigest()
            if actual != f.sha256:
                problems.append(
                    f"{doc.id}: {f.path} sha256 {actual} != manifest {f.sha256}"
                )
    return problems


def main() -> int:
    utf8_stdio()
    docs = load_manifest()
    problems = verify(docs)
    for p in problems:
        print(p, file=sys.stderr)
    n_files = sum(len(d.files) for d in docs)
    print(f"{len(docs)} documents, {n_files} files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
