# Agents and subagents

Which agent does what. The main Claude thread orchestrates and writes code:
it holds the plan, talks to the user, passes gates, commits and merges
results. It does not bulk-read files. Codex is the second, cross-provider
opinion. Roles are provisional until the M3 arena experiment (below) is
measured.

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
