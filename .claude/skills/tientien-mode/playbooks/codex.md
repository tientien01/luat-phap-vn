# Codex (second model)

Read when a route names Codex, before any Codex call. Team mode only: in
solo mode Codex runs only when the user types a `/codex:*` command.

Codex runs on the user's ChatGPT subscription; use it where an independent
model pays off, never as a blocker. The user approved sending this repo's
diffs to OpenAI for these uses (never `.env*` or credentials).

| When | How | Who starts it |
|---|---|---|
| Milestone done, before the PR | `/codex:review --base main --background` | ask the user to type it (model cannot invoke) |
| Contested design choice | `/codex:adversarial-review <focus>` | ask the user to type it |
| Stuck after two failed fixes | `codex:codex-rescue` agent, `--fresh`, prompt says diagnose only, edit nothing | Claude, without asking |
| Large, separable, mechanical work | `codex:codex-rescue` in its own git worktree; Claude reviews and merges | ask the user first, every time |

A role from `roles/` (Scout, Test-author, Builder, Reviewer, Skeptic) runs
on Codex through `scripts/tt_run.py`, which sets the sandbox and runs the
guard (`references/agents.md`); the plugin rows above stay for review and
rescue.

Not for: low-risk tasks, docs, answering questions. The profile's `roles`
says who plays each role; the risk tier (`references/agents.md`) says which
roles run at all.

- One writer per working tree: the Lead edits the feature branch; every
  other writer (Builder or Test-author, either vendor) works in its own
  worktree (a sibling folder, e.g. `../i-dont-know-codex`) on its own
  branch.
- Handoff: every Codex task states goal, file scope, constraints, the SPEC
  file(s) that govern it, acceptance criteria, the test command, and the
  branch plus base commit. Codex confirms `git rev-parse HEAD` matches the
  base commit before starting.
- Contract protection: no agent changes SPEC, acceptance criteria or tests
  to make work pass (no deleted asserts, loosened checks or new skips). If
  one seems wrong, stop and ask the user.
- Findings from any vendor are claims. Act only on those with evidence
  (Evidence in `references/agents.md`); report each as "<vendor>: X
  (verified | not verified)".
- Review loops stop by the rules in `references/agents.md` (Stopping a
  review loop): at most two rounds.
- Integration: merging a Codex branch into the feature branch needs the
  user's explicit OK (ADR 0001 rule 8), asked after reading its diff and
  passing test, ruff and mypy. Push, PR and merge to `main` need it too.
- Availability: the first time a session needs Codex, check readiness
  (`/codex:setup`). Not installed or not logged in → note "Codex
  unavailable" and continue Claude-only.
- Quota: there is no quota query on either vendor. On a usage-limit or
  rate-limit error, treat that vendor as exhausted for the rest of the
  session, do not retry, and tell the user in one line. Its roles move to
  the other vendor; Test-author, Reviewer and Skeptic then run in a fresh-context
  subagent of a different model, labelled "not cross-vendor checked", with
  a cross check parked under the plan's `## Needs your input`.
- Claude out of quota: keep the active plan's Progress current after every
  step, so the user can open Codex in the repo as Lead and resume from the
  plan (or run `/codex:transfer` while Claude still answers). Both out →
  HALT; state is already in files and git.
