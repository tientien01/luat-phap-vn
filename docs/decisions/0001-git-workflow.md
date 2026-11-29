# 0001 Git Workflow

Date: 2026-11-29

## Status

Accepted

## Context

Git rules existed only inside the `tientien-mode` skill and the
`.claude/settings.json` deny list, so other sessions and agents had no
repository authority for branching, commits, or merging. The project has a
single maintainer, a private GitHub remote (`origin`), and no CI yet
(CI is planned in SPEC §8.5).

## Decision

1. **Branches.** `main` is always releasable. Every change, docs included,
   goes on a short-lived branch `<type>/<slug>` (e.g. `feat/m1-parser`) cut
   from an up-to-date `main`.
2. **Commits.** [Conventional Commits](https://www.conventionalcommits.org/):
   `<type>(<scope>): <summary>`, English, imperative, ≤ 72 characters.
   Types: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`, `build`, `ci`,
   `perf`. Optional scope follows SPEC §12 modules: `ingest`, `retrieval`,
   `generation`, `eval`, `api`, `web`, `infra`, `data`. One logical change per
   commit on `main`; work-in-progress commits on a branch are fine.
3. **Integration.** Push the branch, open a PR into `main`, **squash merge**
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
8. **Agents.** Agents may branch and commit locally after the user approves
   the diff; push, PR creation and merge always need the user's explicit OK.

## Alternatives Considered

1. Commit directly to `main` (solo trunk). Rejected: no CI gate and no
   reviewable PR record once CI exists.
2. Merge commits or rebase merge. Rejected: noisy or branch-level commits on
   `main`; squash keeps one reviewed unit per commit.
3. Commit-message linting hook. Deferred: the commit-approval gate covers it;
   add to CI if messages drift.

## Consequences

Positive:

- `git log main` reads as a changelog; each commit is a green, revertible unit.
- Rules apply to every agent and session, not only `tientien-mode`.

Tradeoffs:

- Branch-level commit history is only visible in the GitHub PR.
- Enforcement today is local and optional: hooks can be skipped, and
  `main` is not protected on GitHub (see Follow-Up).

## Follow-Up

- GitHub settings: allow squash merge only; enable auto-delete of head branches.
- Add CI (SPEC §8.5), then branch protection on `main` (requires PR + green
  checks). Branch protection on a private repo may need GitHub Pro; unverified.
- `.claude/settings.json` denies `git push --force:*`; whether that prefix also
  blocks `--force-with-lease` is unverified.
