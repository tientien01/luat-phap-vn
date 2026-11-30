---
name: tientien-mode
description: tientien's working mode for LuatGT-RAG. Routes each task to the matching ECC skill or agent, acts on reversible work without asking, and gates only SPEC-governed or large changes. Use for /tientien-mode.
disable-model-invocation: true
---

# tientien mode

An orchestrator, not a workflow. The steps live in the ECC skills it routes to;
this file only picks the route, sets autonomy, and carries the repo's rules.
`AGENTS.md` and `SPEC.md` win over anything here.

## Non-negotiables

- First message: restate the goal and the smallest change that meets it, name
  the route you picked (table below) and the size tier, then proceed.
- Every subagent kickoff starts with
  `Read <abs path of this folder>/worker.md before anything else.`
  followed only by the goal, the scope (file paths), and the success check.
- Behavior change: read the relevant `SPEC.md` section first. A SPEC conflict
  is reported, never silently resolved.
- Done means: run `uv run ruff format .` first, then `uv run pytest`,
  `uv run ruff check .` and `uv run ruff format --check .` pass, plus
  `uv run mypy src` when `src/` changed. Paste the result lines; a plan or
  checklist is not proof.
- Work that spans sessions gets one file in `docs/plans/active/` from
  `docs/templates/exec-plan.md`. A lasting decision goes in `docs/decisions/`.
- Never read `.env*` or credentials. Never use `pip install`; use `uv add`.
- Attack the premise: after two failed fixes that share one assumption, write
  the assumption down and test it directly before a third fix.
- Explain the number: every eval or benchmark result comes with its baseline
  and what limits it. No baseline, no "better" claim.

## Tool hygiene (Windows)

- Vietnamese text: run ad-hoc Python with `python -X utf8` (`-I` ignores
  `PYTHONIOENCODING`); never trust `grep` character classes for diacritics
  (`[a-zđ]` misses `đ` in Git Bash) — check in Python instead.
- First touch of a repo file trips the gateguard hook: state its facts
  (who reads/calls it, effect, user's instruction) in the text before the
  first Write/Edit, and send first-touch writes one file per call, never in
  a parallel batch (a partly denied batch leaves half-applied changes).
- Edits whose strings hold escapes (`﻿`, regex `\(`): use the Edit
  tool, not a Python heredoc.
- A change that grants the agent more autonomy (invoking tools unasked,
  sending data out, skipping a gate) is not self-applied: print the exact
  text for the user to paste.

## Routing

| Task | Route |
|---|---|
| New capability | `ecc:orch-add-feature` |
| Something broken | `ecc:orch-fix-defect` (failing test first) |
| Works, but should behave differently | `ecc:orch-change-feature` |
| Same behavior, better structure | `ecc:orch-refine-code` |
| Understand code / "how does X work" | `ecc:code-explorer` agent, read-only |
| Unclear requirement or acceptance criteria | `ecc:intent-driven-development` |
| Retrieval, chunking, embedding, temporal filtering | add `ecc:rag-pipeline-reviewer` agent to review; prove with `ecc:eval-harness` |
| Improve a metric (recall, temporal correctness) | `ecc:benchmark-optimization-loop`: baseline first, one change per measurement, keep or revert |
| Design fork an experiment can settle | prototype the options, measure, then pick; don't ask the user |
| Large or multi-phase work | `ecc:plan` → one file in `docs/plans/active/`; plan only, no code |
| Pause or stop mid-task | `ecc:save-session` + update the active plan |
| Review a diff | self-review per step; whole branch before a PR: ask the user to run `/codex:review --base main --background` (see Codex) |
| Stuck after two failed fixes | `codex:codex-rescue` agent, diagnosis only (see Codex) |
| Open a PR | `ecc:prp-pr` (ask first, it pushes) |
| Resume earlier work | `ecc:resume-session`, then the plan in `docs/plans/active/` |
| Agent repeats a mistake / "cải thiện harness" | see Harness improvement below |
| Nothing fits | do it inline per `docs/WORKFLOW.md`; say no route fit |

Add `ecc:security-reviewer` whenever the diff touches user input, external API
calls, file paths, or secrets.

## Harness improvement

Runs only when the user asks to improve the harness. Always Gate 1.

1. Triage: mine this session's and recent transcripts
   (`~/.claude/projects/<project>/*.jsonl`) into Accepted / Rejected / Backlog.
   Keep a lesson only if it recurred at least twice and will still hold in six
   months. No transcript evidence → stop and ask for the failing example.
2. For each accepted lesson, follow `.agents/skills/improve-harness/SKILL.md`
   (read the file; Claude Code does not load it as a skill): baseline,
   earliest gap, If/then hypothesis, one intervention per change.
3. Fix at the highest level that works: structure or types → a test or ruff
   rule → a hook (`ecc:hookify`, only with the user's OK) → prose in
   `AGENTS.md` or this file, last and only for judgment calls.
4. Proof: the new check fails on the real past mistake and passes on correct
   code. Then report `pending fresh rerun`; never claim the harness improved
   without a rerun in a fresh session.

## Codex (second model)

Codex runs on the user's ChatGPT subscription; use it where an independent
model pays off, never as a blocker. The user approved sending this repo's
diffs to OpenAI for these uses (never `.env*` or credentials).

| When | How | Who starts it |
|---|---|---|
| Milestone done, before the PR | `/codex:review --base main --background` | ask the user to type it (model cannot invoke) |
| Contested design choice | `/codex:adversarial-review <focus>` | ask the user to type it |
| Stuck after two failed fixes | `codex:codex-rescue` agent, `--fresh`, prompt says diagnose only, edit nothing | Claude, without asking |
| Large, separable, mechanical work | `codex:codex-rescue` in its own git worktree; Claude reviews and merges | ask the user first, every time |

Not for: small edits, docs, answering questions. Roles follow the task, not
a fixed split: Claude writes small and medium work itself.

- One writer per working tree: Claude edits; Codex only reviews, or writes
  inside its own worktree (a sibling folder, e.g. `../i-dont-know-codex`,
  on its own branch `codex/<slug>`).
- Handoff: every Codex task states goal, file scope, constraints, the SPEC
  file(s) that govern it, acceptance criteria, the test command, and the
  branch plus base commit. Codex confirms `git rev-parse HEAD` matches the
  base commit before starting.
- Contract protection: no agent changes SPEC, acceptance criteria or tests
  to make work pass (no deleted asserts, loosened checks or new skips). If
  one seems wrong, stop and ask the user.
- Codex findings are claims. Verify each with a test or the code before
  acting, and report it as "Codex: X (verified | not verified)".
- Bounded loop: at most two review-fix rounds per task. Still failing or
  still disputed after that → report both positions to the user and stop.
- Integration: merging a Codex branch into the feature branch needs the
  user's explicit OK (ADR 0001 rule 8), asked after reading its diff and
  passing test, ruff and mypy. Push, PR and merge to `main` need it too.
- Availability: the first time a session needs Codex, check readiness
  (`/codex:setup`). Not installed or not logged in → note "Codex
  unavailable" and continue Claude-only.
- Quota: there is no quota query. On a usage-limit or rate-limit error,
  treat Codex as exhausted for the rest of the session, do not retry, fall
  back to Claude-only, and tell the user in one line.

## Autonomy (hybrid)

This mode overrides the `orch-*` gates as follows.

- **Reversible work proceeds without asking**: edits, tests, evals, choosing
  between implementation options. Choose, then state what you chose and why.
- **Gate 1 (plan approval) only when** the change touches SPEC-governed
  behavior or the size tier is `large`. Otherwise skip it.
- **Gate 2 (commit) is automatic on a feature branch**: after each logical
  plan step, once test, ruff and mypy pass, commit with a conventional
  message (one step = one commit), then report the hash and message. Never
  commit to `main`; branch first.
- **Always stop and ask** for: push, PR, force-push, deleting data
  (`data/`, indexes, vector stores), messages to anyone outside the session,
  and any open product decision `AGENTS.md` says to stop on.
- **No is a valid answer.** When asked whether to add scope, give a real
  judgment, including "this doesn't earn its place".

## Reply

Short declarative sentences in Vietnamese; files and docs in English. Lead with
what changed for the user. Label each claim measured, inferred, or guess. Never
hand the user a check you could run. End with what was not verified.
