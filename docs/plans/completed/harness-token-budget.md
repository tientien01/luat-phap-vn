# Execution Plan: Harness token budget

Date: 2026-12-01

## Status

Completed 2026-12-04 (fresh rerun measured on the M3/M4 sessions)

## Outcome

Later sessions carry less context per turn: the user and the agent are
warned past 400k tokens, and the agent works in fewer, fuller turns.

## Context

Baseline, M2 session transcript (704dd831): 751 assistant turns, 216.5M
cache-read tokens, context median 302k, max 504k, 384 turns over 300k;
tool results only ~414k chars. Fresh-session `/context` (user): ~40k
tokens before any message (system tools 13.4k, skills 9.8k, agents 6.7k,
system prompt 4.0k); window 1M, so auto-compact fires only near full.

Triage (`playbooks/harness-improvement.md`):

- Accepted: long sessions never cleared (hook reminders ignored 30 times;
  only the user can `/compact`/`/clear`); many single-edit turns (161
  Edits, gateguard first-touch turns).
- Rejected: disabling plugins (skills + agents ~16.5k of a 40k base;
  ECC carries the routes).
- Backlog (seen once): re-reading ranges already in context; Codex
  `--background` review dying with its launcher on Windows (cause
  unverified: the companion ignores `--background` for reviews; only
  `task --background` detaches a worker).

## Scope

In scope: a context-budget hook (Stop warns the user, UserPromptSubmit
tells the agent), one token-budget rule in `tientien-mode`.

Out of scope: plugin or MCP changes, auto-compact settings.

## Approach

1. `.claude/skills/tientien-mode/hooks/scripts/context_budget.py` (moved
   from `.claude/hooks/` in tientien-mode v0) reads the last assistant `usage` in
   the transcript; past 400k it emits `systemMessage` (Stop) or
   `additionalContext` (UserPromptSubmit). Registered in
   `.claude/settings.json`.
2. `tientien-mode` Non-negotiables: batch independent edits/reads; act on
   the hook warning at the next milestone.

## Progress

- [x] 1. Hook + `tests/test_context_budget_hook.py`; pipe-tested on the M2
      transcript (warns at 233k) and below budget (silent).
- [x] 2. Token-budget rule in `.claude/skills/tientien-mode/SKILL.md`.
- [x] 3. Agent roles: `.claude/skills/tientien-mode/references/agents.md`
      (Gate 1 approved), one Non-negotiable and one route in `SKILL.md`;
      no `AGENTS.md` line (user choice).
- [x] 4. Fresh rerun: next milestone session, compare turns and median
      context with the baseline above. Measured 2026-12-04 (see Result).

## Decisions

- 2026-12-01: user approved Gate 1 and asked for a warning hook.
- 2026-12-01 (auto): threshold 200k, about 5x a fresh session; raised to 400k by the user (200k too tight); warn on
  every stop past it (no snooze) — the user asked for a warning.

- 2026-12-01: agent roles follow pstack patterns (context guard,
  interrogate review, arena); "Claude writes, Codex reviews" stays
  provisional until the M3 arena experiment.

## Needs your input

None.

## Validation

- `bash scripts/check.sh`.
- Fresh-session rerun (step 3); until then the result is pending.

## Result

Measured 2026-12-04 from the session transcripts, one row per assistant
message id (streamed duplicates removed, so the baseline reads 321 turns,
not the 751 records counted above); context = input + cache read + cache
creation tokens:

| Session | Turns | Context median | Max | Turns > 400k |
|---|---|---|---|---|
| M2 baseline (704dd831) | 321 | 255k | 504k | 68 |
| M4 (c6d95172, one compaction) | 213 | 173k | 255k | 0 |
| 8 sessions after the hook (2026-12-02 to 12-04) | 59–235 | 99k–221k | 143k–428k | 0 in 7; 15 in one |

The outcome holds: context per turn is lower and the 400k line is rarely
crossed. Limits: turn counts depend on task size, so "fewer turns" is not
shown; the drop also reflects shorter sessions and one compaction, not the
hook alone.
