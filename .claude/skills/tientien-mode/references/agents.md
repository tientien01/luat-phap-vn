# Agents and subagents

Which agent does what. The main Claude thread orchestrates and writes code:
it holds the plan, talks to the user, passes gates, commits and merges
results. It does not bulk-read files. Codex is the second, cross-provider
opinion. Roles are provisional until the M3 arena experiment (below) is
measured.

## Roles (team mode)

The profile's `roles` maps each role to a runtime. In solo mode the main
thread plays every role except Scout.

| Role | Job | Permissions | Returns |
|---|---|---|---|
| Lead (main thread) | holds plan, talks to the user, gates, commits | all; no bulk reading | - |
| Scout | read, trace flows | read-only | summary with `file:line` |
| Architect | decompose, design, name forks | read-only | plan draft |
| Test-author | acceptance tests from the authority files, without reading the implementation | test files only | failing tests the Builder may not edit |
| Builder | implement one task card | own files or worktree | diff + done-command evidence |
| Verifier | reproduce, run checks | run, no edits | evidence |
| Reviewer | independent review in a fresh context | read-only | findings with evidence |
| Skeptic | adversarial review of a high-risk branch or design | run, no edits | findings with evidence |
| Explainer | walkthrough for the user | read-only | 1-page brief |
| Quality gate (harness) | done command, acceptance tests, `tt_guard` | run, no edits | pass or fail |
| Human (user) | authority, scope, cost, merges | - | decisions |

The checker differs from the maker: Test-author, Reviewer and Skeptic run
on a different model (or vendor) than the Builder, whichever vendor
builds; the profile's `roles` picks them, never a fixed split. Done is
decided by the quality gate: the done command plus the Test-author's
acceptance tests, protected from the Builder by `tt_guard --protect`.

## Three levels of checking

| Level | Who | Context | Counts as independent? |
|---|---|---|---|
| Self-review | Builder, before handing back | same as the build | no |
| Independent review | Reviewer, Skeptic | fresh, findings only | yes, as claims needing evidence |
| Acceptance verification | quality gate | none: tools only | yes: pass or fail |

## Risk tiers

Name the tier in the first message of a task; it decides which roles run.
The highest matching row wins.

| Tier | Signals | Roles |
|---|---|---|
| Low | docs, config, renames, one file already covered by tests | Builder self-review + quality gate |
| Medium | new logic, several files, untested code | + one independent review |
| High | numbers that get reported (metrics, gold data, splits), security or secrets, data loss, authority-governed behavior | + Test-author first, + cross-model review |

## Evidence

A finding is accepted when it carries one of: a test or reproducible
input with its wrong output; the authority or contract sentence it
breaks plus the code path (`file:line`); a static-analysis result; a data
flow from untrusted input to a sink; a measured number with its baseline.
Otherwise it is "not verified" and nothing changes. A fix for an accepted
behavior defect lands with a regression test (from the Test-author when
the tier is high).

## Stopping a review loop

- Done when the quality gate passes and no accepted high or medium
  finding is open.
- At most two review-fix rounds; a round with no new verified high or
  medium finding ends the loop early.
- A re-review covers only the fix diff. A dismissed finding reopens only
  with new evidence.
- Triage: defect with evidence → fix; contract or authority question →
  the user; preference with no repository rule → note it, change nothing.
- A fix that turns a passing acceptance test red is reverted.
- Still disputed after two rounds → report both positions to the user
  and stop.

Scout, Test-author, Builder, Reviewer and Skeptic have files in `roles/`
(vendor-free). `scripts/gen_roles.py` turns them into subagents named
`tt-<role>`: `.claude/agents/` for Claude Code, `.codex/agents/` for Codex,
with the Claude model taken from the profile's `roles`. Edit `roles/`, then
rerun the script; a test fails when the generated files are stale. When a
brick offers the role (e.g. `ecc:code-explorer` for Scout), either may be
used.

Enforcing permissions (a role file is only an instruction):
- Codex roles start through `scripts/tt_run.py <role> <card>`, never a
  bare `codex exec`: it picks the sandbox from the role's level (read-only;
  run-only in a throwaway worktree; writers only in a linked worktree,
  `--cwd`) and the model and effort from the profile.
- Every role on any vendor ends with `scripts/tt_guard.py`: take
  `snapshot` before the kickoff, run `check <role> <snapshot>` after
  (`--allow` the card's scope, `--protect` the Test-author's tests). A
  violation discards the result; the guard only reports, the Lead reverts.
- Writers (Test-author, Builder) work in their own worktree
  (`git worktree add <dir> -b <branch>`); Lead merges after the guard and
  the done command pass.

## By phase

| Phase | Agent | Returns |
|---|---|---|
| Read many files, trace a flow | `Explore` or `ecc:code-explorer` | Summary with `file:line`, never whole files |
| Large task or design fork | `ecc:planner`, `ecc:architect` | Draft the main thread copies into the plan |
| Per-step review | `ecc:python-reviewer`, plus `ecc:silent-failure-hunter` or `ecc:pr-test-analyzer` when relevant, in parallel | Findings; the main thread merges them |
| Topic review | `ecc:rag-pipeline-reviewer` (retrieval, chunking, from M3), `ecc:security-reviewer` (input, external calls, secrets) | Findings |
| Branch review | Codex review in the background (rule below) plus one ECC reviewer | Merged findings: act / consider / dismiss; the merger never edits |
| Stuck after two failed fixes | `codex:codex-rescue`, diagnosis only | Root-cause hypothesis |
| Two viable designs | Arena: main thread builds A, `codex:codex-rescue` builds B in its own worktree | Both measured against one rubric, then pick |
| Library docs, web pages | `ecc:docs-lookup`, `web-fetch` | Short answer with sources |

## Rules

- At most 3-5 agents at once; the user is the only reviewer.
- Nesting at most 2 levels: Lead may start a sub-lead, which may start
  specialists. One Reviewer per 3-4 Builders. An agent stuck for 3 rounds
  is stopped and its task reassigned.
- One file, one writer. Parallel writers get `isolation: "worktree"`.
- Every kickoff follows the `worker.md` rule in `SKILL.md`: goal, scope
  (file paths), success check. Ask for a summary, not raw output.
- Cheaper models (Haiku, Sonnet) suit exploration and review; keep the main
  thread on the strongest model.
- Codex runs in the background: start the companion with `--wait` inside a
  Bash call with `run_in_background: true`, and keep working until its
  completion notice. Never `task --background` (detached worker) on
  Windows. `/codex:review --background` is fine: the companion ignores the
  flag for reviews, and the command itself uses a background Bash call.
- Skip delegation for small edits: a subagent starts cold and re-reads.

## Open experiments

The role-to-model mapping in the profile is provisional until these are
measured. Two separate experiments, so one does not confound the other.
Published evidence (cross-model code revision on single-function
benchmarks) does not transfer directly: there the reviewer rewrote the
program; here reviewers only report.

- **R, Reviewer.** Freeze one real diff with known, verified defects
  (plus a few seeded ones). Arms: no review; Builder self-review in the
  same context; same-model review in a fresh context; cross-model review
  in a fresh context. Same task card and effort, findings only, 2-3 runs
  per arm. Measure verified defects, false positives, severity, tokens,
  time. Disputed findings are graded by the user without knowing the arm.
- **T, Test-author.** Same authority and contract, worktree at the commit
  before the implementation. Arms: one model per vendor, 2 runs each.
  Measure whether the suite fails on the frozen buggy commit (its known
  defects as natural mutants), tests that contradict the contract, and
  acceptance criteria covered.

Small samples: report counts, never "better". Update this file with the
result.
