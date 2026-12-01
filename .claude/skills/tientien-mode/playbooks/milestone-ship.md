# Milestone ship

Read when a milestone's "Done when" (SPEC §13) looks met, or the user asks to
open its PR. Copy the steps into the todo list; a skipped step keeps
`skip: <reason>`.

1. Plan: every Progress item checked or marked with a reason; draft `## Result`
   (verified outcome, limitations, follow-up).
2. Review: with `codex` in the profile's `bricks`, ask the user to run
   `/codex:review --base main --background` (`playbooks/codex.md`);
   otherwise run a read-only reviewer subagent on the branch diff. Verify
   every finding, fix the real ones, at most two rounds.
3. Checks: `bash scripts/check.sh` passes; paste the result lines. If the
   diff is large or touches the profile's `authority` files, write the brief
   from `skills/explain/SKILL.md` before step 4.
4. HALT for the user's OK, then push and `gh pr create`. If `api.github.com`
   is unreachable, give `https://github.com/<owner>/<repo>/pull/new/<branch>`
   plus the title and body; do not retry in a loop.
5. After the user merges and CI is green: tag `m<N>` on the squash commit and
   push the tag (user's OK); delete the local branch (`git branch -D`, it was
   squash-merged; state the rollback `git branch <name> <sha>`).
6. On a new branch from `main`: move the plan to `docs/plans/completed/` with
   Status `Completed <date> (PR #, commit, tag)`; push and open its PR.
