"""Turn a manifest document's files into normalized paragraph lines (SPEC §5.4).

Legacy `.doc` files are exported once to UTF-8 text with headless LibreOffice
into `data/processed/txt/` (the export renders Word auto-numbering, which the
.docx text model drops). `data/raw/` stays untouched so hashes hold.
"""

import hashlib
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

import docx
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

from luatgt.ingest.fetch import Document

EXPORTED = Path("data/processed/txt")
_WINDOWS_SOFFICE = Path("C:/Program Files/LibreOffice/program/soffice.com")
# Công báo page furniture: running headers, page numbers, part continuations.
_NOISE = re.compile(
    r"^(\((Xem tiếp|Tiếp theo) Công báo.*\)|CÔNG BÁO/Số .*|\d{1,4}|"
    r"\d{1,4} CÔNG BÁO/Số .*|.*CÔNG BÁO/Số [\d +]+/Ngày [\d-]+.*)$"
)
# A later Công báo part repeats the document header and then says where it
# continues from; everything up to and including this marker is header.
_CONTINUED = re.compile(r"^\(Tiếp theo Công báo.*\)$")
# Signature block after the last Article; everything from here on is dropped.
_SIGNATURE = re.compile(r"^(TM\. |KT\. |CHỦ TỊCH QUỐC HỘI$|Nơi nhận:)")


def normalize(line: str) -> str:
    """NFC, BOM and non-breaking spaces removed, whitespace collapsed."""
    line = unicodedata.normalize("NFC", line)
    line = line.replace("\ufeff", "").replace("\xad", "").replace("\xa0", " ")
    return " ".join(line.split())


def _soffice() -> str:
    found = shutil.which("soffice") or (
        str(_WINDOWS_SOFFICE) if _WINDOWS_SOFFICE.exists() else None
    )
    if found is None:
        raise RuntimeError(
            "LibreOffice (soffice) not found; install it to read .doc files"
        )
    return found


def export_text(src: Path, out_dir: Path = EXPORTED) -> Path:
    """UTF-8 text export of a legacy .doc, cached per source content."""
    with src.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()[:16]
    out = out_dir / f"{src.stem}.{digest}.txt"
    if not out.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                _soffice(),
                "--headless",
                "--convert-to",
                "txt:Text (encoded):UTF8",
                "--outdir",
                str(out_dir),
                str(src),
            ],
            check=True,
            capture_output=True,
        )
        exported = out_dir / f"{src.stem}.txt"
        if not exported.exists():
            raise RuntimeError(f"LibreOffice could not export {src}")
        exported.replace(out)
    return out


def _auto_numbered(p: Paragraph) -> bool:
    """Numbering set on the paragraph or inherited from its style chain."""
    if p._p.pPr is not None and p._p.pPr.numPr is not None:
        return True
    style = p.style
    while style is not None:
        ppr = style.element.pPr
        if ppr is not None and ppr.numPr is not None:
            return True
        style = style.base_style
    return False


def _docx_paragraphs(path: Path) -> list[str]:
    paragraphs = docx.Document(str(path)).paragraphs
    for p in paragraphs:
        if p.text.strip() and _auto_numbered(p):
            # python-docx drops auto-numbers; a silent loss would merge clauses.
            raise ValueError(
                f"{path}: auto-numbered paragraph not supported: {p.text[:60]!r}"
            )
    return [p.text for p in paragraphs]


def strip_continued_header(lines: list[str], path: Path) -> list[str]:
    """Drop a later part's repeated header through its "(Tiếp theo …)" marker."""
    for i, ln in enumerate(lines[:20]):
        if _CONTINUED.match(ln):
            return lines[i + 1 :]
    raise ValueError(f"{path}: later part has no '(Tiếp theo Công báo ...)' marker")


def file_lines(
    path: Path, out_dir: Path = EXPORTED, continued: bool = False
) -> list[str]:
    """Non-empty normalized lines of one file, page noise and signature removed.
    `continued` marks a later part whose repeated header must be stripped."""
    if path.suffix == ".pdf":
        raw = [
            ln
            for pg in PdfReader(path).pages
            for ln in (pg.extract_text() or "").splitlines()
        ]
    elif path.suffix == ".docx":
        raw = _docx_paragraphs(path)
    else:
        raw = export_text(path, out_dir).read_text(encoding="utf-8").splitlines()
    norm = [ln for ln in map(normalize, raw) if ln]
    if continued:
        norm = strip_continued_header(norm, path)
    lines: list[str] = []
    for ln in norm:
        if _SIGNATURE.match(ln):
            break
        if not _NOISE.match(ln):
            lines.append(ln)
    return lines


def document_lines(doc: Document, root: Path = Path()) -> list[list[str]]:
    """Lines of each part, in manifest order."""
    return [
        file_lines(root / f.path, root / EXPORTED, continued=i > 0)
        for i, f in enumerate(doc.files)
    ]
