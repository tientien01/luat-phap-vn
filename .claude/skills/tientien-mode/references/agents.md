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
| Reviewer | quick same-vendor review | read-only | findings |
| Skeptic | adversarial review from the other vendor | read-only | findings, each verified before acting |
| Explainer | walkthrough for the user | read-only | 1-page brief |

The checker differs from the maker: Test-author and Skeptic run on a
different vendor or model than the Builder. Done is decided by checks the
Builder did not write.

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

## Open experiment (M3)

Is "Claude writes, Codex reviews" better than the reverse? Run 2-3 real
tasks both ways in separate worktrees; measure first-try `check.sh` pass,
real defects found by the reviewer, defects left (a final cross review),
tokens, time and user interventions. 2-3 tasks only lean one way; they do
not prove it. Update this file with the result.
