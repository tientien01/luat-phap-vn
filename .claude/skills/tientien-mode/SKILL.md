---
name: tientien-mode
description: tientien's working mode. Routes each task to a capability served by an installed brick (engine or skill pack) or a fallback playbook, acts on reversible work without asking, and gates only authority-governed or large changes. Project specifics come from .tientien/profile.yaml. Use for /tientien-mode.
disable-model-invocation: true
argument-hint: "[solo|team] [task]"
---

# tientien mode

A working contract, not an engine: it decides who does what, when to stop
for the human, and what evidence counts as done. How is delegated to
whatever is installed. `AGENTS.md` and the profile's `authority` files win
over anything here.

## Start

- Read `.tientien/profile.yaml` (repo root), then `core/principles.md` and
  `core/autonomy.md` (paths relative to this folder). They hold for every
  route. No profile: ask once for the done command and authority files.
- Before resuming work, read the active plan for the task in the profile's
  `plans` folder; injected session state only lists the plans.
- First message: state the mode, restate the goal and the smallest change
  that meets it, name the route you picked (table below), the size tier
  and the risk tier (`references/agents.md`), then proceed.

## Mode

Arguments: `$ARGUMENTS`. A first word `solo` or `team` writes that word to
the `mode` file in `.tientien/state/` (personal, never committed); the rest
is the task. A task after it is one-shot: run it in that mode, then restore
the previous mode. No word: read that file, else the profile's `mode`,
else `solo`.

- `solo`: you play every role (code, tests, checks); read-only Scout
  subagents only. Skip `playbooks/codex.md` routes; Codex runs only when the
  user types a `/codex:*` command. When a team trigger fires (large
  separable work, two failed fixes, design fork, branch review before a
  PR), suggest `/tientien-mode team` in one line and continue solo.
- `team`: assign roles from the profile's `roles` per `references/agents.md`.
- Never change the mode on your own: it changes autonomy.
- A route that names a file in this folder: read it before acting and copy
  its steps into the todo list; a skipped step keeps `skip: <reason>`.

## Routing

Pick the row, then use the first brick whose prefix (`ecc:` → `ecc`,
`playbooks/codex.md` → `codex`) is in the profile's `bricks` and whose
named skill or agent is listed in this session. None available → the
fallback, which needs no engine. Add the profile's `routes`
rows to this table.

| Task | Brick (in order) | Fallback |
|---|---|---|
| New capability | `ecc:orch-add-feature` | plan, failing test, implement, done command, self-review |
| Something broken | `ecc:orch-fix-defect` | failing regression test, fix, done command |
| Works, but should behave differently | `ecc:orch-change-feature` | update tests to the new behavior, change, done command |
| Same behavior, better structure | `ecc:orch-refine-code` | done command green before and after each move |
| Understand code / "how does X work" | `ecc:code-explorer` agent | read-only subagent, summary with `file:line` |
| Explain for the human / before shipping a large diff | - | `skills/explain/SKILL.md` |
| Unclear requirement or acceptance criteria | `ecc:intent-driven-development` | ask gate (`core/autonomy.md`), PARK what survives |
| Improve a metric | `ecc:benchmark-optimization-loop` | `skills/measure/SKILL.md` |
| Design fork an experiment can settle | - | prototype the options, measure, then pick; don't ask the user |
| Large or multi-phase work | `ecc:plan`, then save its plan as a file from `templates.plan` in the profile's `plans` folder | one plan file from `templates.plan`; plan only, no code |
| Pause or stop mid-task | `ecc:save-session` | update the active plan's Progress |
| Resume earlier work | `ecc:resume-session` | read the active plan |
| Review a diff | by risk tier (`references/agents.md`): self-review, independent review, Skeptic; whole branch: `playbooks/codex.md` | read-only reviewer subagent |
| Stuck after two failed fixes | - | `skills/root-cause/SKILL.md`; its second opinion is `playbooks/codex.md` (diagnosis only) when `codex` is a brick |
| Milestone done / open its PR | - | `playbooks/milestone-ship.md` |
| Agent repeats a mistake / "cải thiện harness" | - | `playbooks/harness-improvement.md` |
| Pick an agent or subagent | - | `references/agents.md` |
| Shell or file work on a Windows machine | - | `references/windows.md`, once per session |
| Nothing fits | - | the profile's `workflow` file; say no route fit |

Add a security review (`ecc:security-reviewer`; fallback: a read-only
reviewer subagent on input, external calls, file paths and secrets) whenever
the diff touches user input, external API calls, file paths, or secrets.
