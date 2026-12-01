---
name: tientien-mode
description: tientien's working mode for LuatGT-RAG. Routes each task to the matching ECC skill or agent, acts on reversible work without asking, and gates only SPEC-governed or large changes. Use for /tientien-mode.
disable-model-invocation: true
---

# tientien mode

An orchestrator, not a workflow. The steps live in the ECC skills and the
local `playbooks/` it routes to; this file only picks the route, sets
autonomy, and carries the repo's rules. `AGENTS.md` and `SPEC.md` win over
anything here.

## Non-negotiables

- Before acting, read `core/principles.md` and `core/autonomy.md` (paths
  relative to this folder). They hold for every route.
- First message: restate the goal and the smallest change that meets it, name
  the route you picked (table below) and the size tier, then proceed.
- A route that names `playbooks/<x>.md` or `references/<x>.md` (paths relative
  to this folder): read it before acting and copy its steps into the todo
  list; a skipped step keeps `skip: <reason>`.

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
| Review a diff | self-review per step; whole branch: `playbooks/codex.md` |
| Stuck after two failed fixes | `playbooks/codex.md` (diagnosis only) |
| Any Codex use | `playbooks/codex.md` |
| Milestone done / open its PR | `playbooks/milestone-ship.md` |
| Resume earlier work | `ecc:resume-session`, then the plan in `docs/plans/active/` |
| Agent repeats a mistake / "cải thiện harness" | `playbooks/harness-improvement.md` |
| Shell or file work on this Windows machine | `references/windows.md`, once per session |
| Pick an agent or subagent | `references/agents.md` |
| Nothing fits | do it inline per `docs/WORKFLOW.md`; say no route fit |

Add `ecc:security-reviewer` whenever the diff touches user input, external API
calls, file paths, or secrets.
