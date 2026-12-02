# Friction log

Raw evidence for tientien-mode self-improvement (`playbooks/harness-improvement.md`).
Append one line per signal; never edit past lines. Signals: the user corrects
or reverts the agent, an auto decision is overridden, a suggestion is
declined, a check or gate fails, a bounded loop hits its limit, a question
should have passed the ask gate, no route fit, a token or time overrun,
the user asks to re-explain a decision, plan or proposal.

Format: `- YYYY-MM-DD | signal | evidence (file, commit, quote) | suspected rule or playbook`

- 2026-12-01 | gate friction | gateguard denied the first Write of each new or untouched file (8 denials while building v0), each costing a resend | `references/windows.md` gateguard note; hook config
- 2026-12-02 | gate friction | v0 build total: 19 gateguard denials across steps 1-8, roughly one per first-touched file; facts stated before a call never counted | gateguard config (candidate for `tt-improve`; autonomy change, needs the user)
- 2026-12-02 | gate friction | Codex-fix round: 7 gateguard denials, one per first-touched file, incl. batched edits denied as a group | gateguard config
- 2026-12-02 | gate friction | Codex round 2: 1 more gateguard denial (core/principles.md first touch) | gateguard config
- 2026-12-02 | agent slip | Lead wrote 4 LF files with Python `Path.write_text` on Windows; it emitted CRLF (git warned), fixed by rewriting bytes | `references/windows.md`: use write_bytes or newline="\n"
- 2026-12-02 | tool failure | Agent isolation:"worktree" refused: git resolves the worktree to D:/... while the session path is d:/... (drive-letter case) | `references/windows.md`: create worktrees with `git worktree add` and pass the path
- 2026-12-02 | tool failure | tt_run `--allow` replaced the profile's `tests` globs instead of adding to them, so the Test-author's in-scope tests/test_eval_*.py were flagged | tt_run/tt_guard: union `--allow` with the role's default globs
- 2026-12-02 | overridden decision | Lead proposed dropping/rewording 8 lint-flagged samples from the flag text alone; reading the reviewed question against both source versions showed 5 proposals wrong | read the reviewed question and the full source before proposing a fix for a lint flag
