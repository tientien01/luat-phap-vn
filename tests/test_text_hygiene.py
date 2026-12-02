"""Tracked text files hold no control characters.

Friction 2026-12-03: an escape in a Python heredoc wrote U+0008 (backspace)
into a regex in eval/metrics/answer.py, which then silently matched nothing.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# C0 controls except tab, LF and CR, plus DEL; built from code points so this
# file holds no escape that could itself turn into the real character
_CONTROL = re.compile(
    "[" + "".join(map(chr, [*range(1, 9), 11, 12, *range(14, 32), 127])) + "]"
)


def control_chars(text: str) -> list[tuple[int, str]]:
    """(line number, code point) of each control character in `text`."""
    return [
        (text.count("\n", 0, m.start()) + 1, f"U+{ord(m.group()):04X}")
        for m in _CONTROL.finditer(text)
    ]


def _tracked_text_files() -> dict[str, str]:
    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout.decode("utf-8")
    out: dict[str, str] = {}
    for name in filter(None, listing.split("\0")):
        path = ROOT / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:  # binary, as git decides
            continue
        try:
            out[name] = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
    return out


def test_detects_backspace_written_by_a_heredoc_escape() -> None:
    regex_line = 'r"' + chr(8) + '(\\d{1,2})"  # 01/7/2024'
    assert control_chars("ok\n" + regex_line) == [(2, "U+0008")]


def test_allows_tab_newline_and_carriage_return() -> None:
    assert control_chars("a\tb\r\nc\n") == []


def test_tracked_text_files_have_no_control_characters() -> None:
    found = {
        name: hits
        for name, text in _tracked_text_files().items()
        if (hits := control_chars(text))
    }
    assert not found, f"control characters (file: [(line, char)]): {found}"
