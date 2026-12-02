# Execution Plan: tientien-mode solo/team modes

Date: 2026-12-02

## Status

Active

## Outcome

`/tientien-mode` runs solo by default (one Claude agent does code, tests,
checks; no Codex unless the user types a `/codex:*` command).
`/tientien-mode team` switches to the multi-agent setup and the choice
persists across sessions on this machine; `/tientien-mode solo` switches
back; `/tientien-mode team <task>` is one-shot. The session start hook
shows the current mode.

## Context

- Design: `docs/plans/active/tientien-mode-design.md` sections 7 and 7.1.
- Router: `.claude/skills/tientien-mode/SKILL.md` (<= 100 lines, checked by
  `scripts/doctor.py`).
- Hook: `.claude/skills/tientien-mode/hooks/scripts/session_state.py`,
  test `tests/test_session_state_hook.py`.

## Scope

In scope:

- Mode switch in the router; mode state file (gitignored); profile `mode`
  and `roles`; hook prints the mode; role table and nesting limit in
  `references/agents.md`; `playbooks/codex.md` team-only, quota fallback
  for both vendors.

Out of scope:

- `tt-run`, per-vendor role generation, Codex as Builder or Test-author
  (design v2), calling Codex CLI directly instead of the plugin.

## Approach

1. `.gitignore` the mode file; add `mode: solo` and `roles:` to the profile.
2. Hook: resolve mode (state file, then profile `mode`, then `solo`) and
   print it first; test the three cases.
3. Router: a Mode section; Codex routes apply only in team mode.
4. `references/agents.md`: role table, nesting limit; `playbooks/codex.md`:
   team-only, two-vendor quota fallback.
5. Validate: `bash scripts/check.sh`, `tt-doctor`, run the hook by hand.

## Risks And Recovery

- Router grows past 100 lines: keep the Mode section short; doctor fails.
- Rollback: revert the branch commit; no data involved.

## Progress

- [x] 1. Gitignore + profile.
- [x] 2. Hook + tests.
- [x] 3. Router Mode section.
- [x] 4. agents.md + codex.md.
- [x] 5. Validation: check.sh green (94 passed, ruff, mypy), tt-doctor ok,
  mode file ignored by git and read by the hook (`team`).
- [ ] 6. Live try: `/tientien-mode team` in a real session writes the file
  and a new session's hook shows `mode: team` (user).
- [x] 7. Role files (user asked, 2026-12-02): `roles/{scout,test-author,
  builder,reviewer,skeptic}.md`, `scripts/gen_roles.py` writes
  `.claude/agents/tt-*.md` and `.codex/agents/tt-*.toml`; drift test,
  doctor checks roles for project terms. check.sh green (98 passed).
- [ ] 8. Live try: a new Claude Code session lists `tt-scout` etc. as
  agent types (seen 2026-12-02 in the same session); `codex` in this repo
  sees `tt-*` agents (`/agent`) — Codex side not checked.
- [x] 9. Enforce permissions (user asked, 2026-12-02): `scripts/tt_guard.py`
  (snapshot/check, any vendor), `scripts/tt_run.py` (Codex sandbox per
  level, writers only in a linked worktree, run-only in a throwaway
  worktree), profile `codex:<model>@<effort>` and `tests`. check.sh green
  (106 passed). Live: `tt_run.py scout` answered correctly under
  `-s read-only`, no file written, guard ok (~24.6k tokens).

## Decisions

- 2026-12-02: Mode file is not committed (user): a personal working
  choice; the profile `mode` is the committed project default.
- 2026-12-02: Codex keeps using the plugin in this step; direct Codex CLI
  waits for v2 (smallest change).

## Needs your input

- (none)

## Validation

- Focused proof: hook tests for missing, `team`, and unknown mode values.
- Integration or end-to-end proof: run the hook with this repo's state.
- Repository-required checks: `bash scripts/check.sh`, `tt-doctor`.
