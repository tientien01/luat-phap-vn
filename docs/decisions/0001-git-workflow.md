# 0001 Git Workflow

Date: 2026-11-29

## Status

Accepted

## Context

Git rules existed only inside the `tientien-mode` skill and the
`.claude/settings.json` deny list, so other sessions and agents had no
repository authority for branching, commits, or merging. The project has a
single maintainer, a public GitHub remote (`origin`), and no CI yet
(CI is planned in SPEC §8.5).

## Decision

1. **Branches.** `main` is always releasable. Every change, docs included,
   goes on a branch `<type>/<slug>` cut from an up-to-date `main`. During
   milestone work, one branch lives for the whole milestone (e.g.
   `feat/m1-parser`) and collects all of its commits.
2. **Commits.** [Conventional Commits](https://www.conventionalcommits.org/):
   `<type>(<scope>): <summary>`, English, imperative, ≤ 72 characters.
   Types: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`, `build`, `ci`,
   `perf`. Optional scope follows SPEC §12 modules: `ingest`, `retrieval`,
   `generation`, `eval`, `api`, `web`, `infra`, `data`. One logical change per
   commit on `main`; work-in-progress commits on a branch are fine.
3. **Integration.** Pushing the branch for backup is fine at any time. Open
   a PR into `main` only when the milestone's "Done when" (SPEC §13) is met,
   then **squash merge**
   (PR title becomes the commit message, so it follows rule 2), delete the
   branch. Once CI exists, merge only when it is green.
4. **Sync.** `pull.rebase = true`. Rebase the branch onto `main` before
   merging. Never rewrite `main`. Force-push only with `--force-with-lease`,
   only on your own branch.
5. **Tags.** Tag `main` at each milestone (`m1` … `m8`) and `v1.0.0` at
   release, so eval reports (SPEC §11.4) can name a stable point.
6. **Line endings.** `.gitattributes` stores text as LF.
7. **Local checks.** pre-commit runs ruff lint + format and basic hygiene
   hooks on every commit. Never bypass with `--no-verify`.
8. **Agents.** On a feature branch, agents commit on their own after each
   logical step once the repository checks pass, and report the commit
   (amended 2026-11-30; previously each diff needed user approval). Push, PR
   creation and merge always need the user's explicit OK.

## Alternatives Considered

1. Commit directly to `main` (solo trunk). Rejected: no CI gate and no
   reviewable PR record once CI exists.
2. Merge commits or rebase merge. Rejected: noisy or branch-level commits on
   `main`; squash keeps one reviewed unit per commit.
3. Commit-message linting hook. Deferred: squash merge makes the PR title
   the only message on `main`; add to CI if messages drift.
4. One PR per change (amended 2026-11-30). Rejected: waiting on CI and
   merge for every small change slowed solo milestone work; one PR per
   milestone keeps the CI gate on `main` with less overhead.

## Consequences

Positive:

- `git log main` reads as a changelog; each commit is a green, revertible unit.
- Rules apply to every agent and session, not only `tientien-mode`.

Tradeoffs:

- Branch-level commit history is only visible in the GitHub PR.
- Local hooks can be skipped; GitHub enforcement (below) is the backstop.

## Enforcement (GitHub, 2026-11-29)

- CI: `.github/workflows/ci.yml` runs ruff, mypy and pytest on every PR and
  push to `main`.
- Branch protection on `main`: PR required (0 approvals, solo maintainer),
  status check `python` required and branch up to date with `main`, applies
  to admins, linear history, no force-push, no deletion.
- Repository: squash merge only (title/body from the PR), head branches
  auto-deleted on merge.

## Follow-Up

- `.claude/settings.json` denies `git push --force:*`; whether that prefix also
  blocks `--force-with-lease` is unverified.
