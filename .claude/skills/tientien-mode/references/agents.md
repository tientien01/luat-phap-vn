# Agents and subagents

Which agent does what. The Lead (main thread) orchestrates and writes
code: it holds the plan, talks to the user, passes gates, commits and
merges results. It does not bulk-read files. A second vendor's model gives
the cross-provider opinion (Second model, below). Roles are provisional
until the experiments below are measured.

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
`tt-<role>`, one agent file per runtime (`adapters/claude-code.md`,
`adapters/codex.md`), with models taken from the profile's `roles`. Edit
`roles/`, then rerun the script; a test fails when the generated files are
stale. When a brick offers the role (e.g. `cap:explore` for Scout), either
may be used.

Enforcing permissions (a role file is only an instruction):
- A role on a runtime without its own sandbox starts through its
  launcher (`adapters/codex.md`: `scripts/tt_run.py`), which picks the
  sandbox from the role's level (read-only; run-only in a throwaway
  worktree; writers only in a linked worktree) and the model and effort
  from the profile.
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
| Read many files, trace a flow | `cap:explore`, else the Scout role | Summary with `file:line`, never whole files |
| Large task or design fork | `cap:design` | Draft the main thread copies into the plan |
| Per-step review | Reviewer role, plus `cap:language-review` and `cap:focused-review` when relevant, in parallel | Findings; the main thread merges them |
| Topic review | the profile's `routes`, `cap:security-review` (input, external calls, secrets) | Findings |
| Branch review | `cap:branch-review` in the background plus one `cap:language-review` | Merged findings: act / consider / dismiss; the merger never edits |
| Stuck after two failed fixes | `cap:rescue`, diagnosis only | Root-cause hypothesis |
| Two viable designs | Arena: main thread builds A, `cap:arena-build` builds B in its own worktree | Both measured against one rubric, then pick |
| Library docs, web pages | `cap:docs-lookup`, a web-fetch agent | Short answer with sources |

## Rules

- At most 3-5 agents at once; the user is the only reviewer.
- Nesting at most 2 levels: Lead may start a sub-lead, which may start
  specialists. One Reviewer per 3-4 Builders. An agent stuck for 3 rounds
  is stopped and its task reassigned.
- One file, one writer. Parallel writers each get their own worktree
  (how: `adapters/claude-code.md`).
- Every kickoff follows the `worker.md` rule in `SKILL.md`: goal, scope
  (file paths), success check. Ask for a summary, not raw output.
- Cheaper models suit exploration and review; keep the main thread on
  the strongest model.
- A second model runs in the background while the Lead keeps working
  (`adapters/codex.md`).
- Skip delegation for small edits: a subagent starts cold and re-reads.

## Second model

A second vendor's model (catalog bricks with `second_model`; specifics in
the vendor's adapter, e.g. `adapters/codex.md`) is used where an
independent model pays off, never as a blocker; in solo mode only when the
user starts it.

- Not for low-risk tasks, docs, or answering questions.
- One writer per working tree: the Lead edits the feature branch; every
  other writer (Builder or Test-author, either vendor) works in its own
  worktree (a sibling folder) on its own branch.
- Handoff: every task card states goal, file scope, constraints, the
  authority files that govern it, acceptance criteria, the test command,
  and the branch plus base commit. The worker confirms `git rev-parse HEAD`
  matches the base commit before starting.
- Contract protection: no agent changes authority files, acceptance
  criteria or tests to make work pass (no deleted asserts, loosened checks
  or new skips). If one seems wrong, stop and ask the user.
- Findings from any vendor are claims (Evidence); report each as
  "<vendor>: X (verified | not verified)".
- Integration: merging another writer's branch into the feature branch
  needs the user's explicit OK, asked after reading its diff and passing
  the done command. Push, PR and merge to `main` need it too.
- Quota: there is no quota query on either vendor. On a usage-limit or
  rate-limit error, treat that vendor as exhausted for the session, do not
  retry, and tell the user in one line. Its roles move to the other
  vendor; Test-author, Reviewer and Skeptic then run in a fresh-context
  subagent of a different model, labelled "not cross-vendor checked", with
  a cross check parked under the plan's `## Needs your input`.
- Lead out of quota: keep the active plan's Progress current after every
  step, so the user can resume with the other vendor as Lead (its
  adapter). Both out → HALT; state is already in files and git.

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
