# Tool hygiene (Windows)

Read once per session before shell or file work on this machine.

- Vietnamese text: run ad-hoc Python with `python -X utf8` (`-I` ignores
  `PYTHONIOENCODING`); never trust `grep` character classes for diacritics
  (`[a-zđ]` misses `đ` in Git Bash) — check in Python instead.
- Hooks of installed bricks may deny edits by design; their notes are in
  `catalog/bricks.yaml` (`notes`).
- Edits whose strings hold escapes (U+FEFF BOM, regex `\(`): use the Edit
  tool, not a Python heredoc; write the code point by name in prose, since
  an escape in a tool argument can turn into the real character.
