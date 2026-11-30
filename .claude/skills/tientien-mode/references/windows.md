# Tool hygiene (Windows)

Read once per session before shell or file work on this machine.

- Vietnamese text: run ad-hoc Python with `python -X utf8` (`-I` ignores
  `PYTHONIOENCODING`); never trust `grep` character classes for diacritics
  (`[a-zđ]` misses `đ` in Git Bash) — check in Python instead.
- The gateguard hook denies the first Write/Edit of every new or untouched
  file once, by design, even when its facts were stated beforehand. Answer
  the facts it lists (who reads/calls the file, effect, user's instruction)
  and resend the same call. Send first-touch writes one file per call, never
  in a parallel batch (a partly denied batch leaves half-applied changes).
- Edits whose strings hold escapes (U+FEFF BOM, regex `\(`): use the Edit
  tool, not a Python heredoc; write the code point by name in prose, since
  an escape in a tool argument can turn into the real character.
