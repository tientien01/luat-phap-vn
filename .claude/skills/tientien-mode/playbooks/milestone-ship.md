# Milestone ship

Read when a milestone's "Done when" (authority files) looks met, or the user asks to
open its PR. Copy the steps into the todo list; a skipped step keeps
`skip: <reason>`.

1. Plan: every Progress item checked or marked with a reason; draft `## Result`
   (verified outcome, limitations, follow-up).
2. Review: `cap:branch-review` when a brick offers it; otherwise run a
   read-only reviewer subagent on the branch diff. Act only on findings
   with evidence; stop per `references/agents.md` (Stopping a review loop).
3. Checks: the profile's `done` command passes; paste the result lines. If the
   diff is large or touches the profile's `authority` files, write the brief
   from `skills/explain/SKILL.md` before step 4. Run `cap:debt-ledger` when
   a brick offers it: a shortcut this branch added without an upgrade
   trigger gets one, and the ledger goes in the plan's `## Result`.
4. HALT for the user's OK, then push and `gh pr create`. If `api.github.com`
   is unreachable, give `https://github.com/<owner>/<repo>/pull/new/<branch>`
   plus the title and body; do not retry in a loop.
5. After the user merges and CI is green: tag `m<N>` on the squash commit and
   push the tag (user's OK); delete the local branch (`git branch -D`, it was
   squash-merged; state the rollback `git branch <name> <sha>`).
6. On a new branch from `main`: move the plan to `docs/plans/completed/` with
   Status `Completed <date> (PR #, commit, tag)`; push and open its PR.
