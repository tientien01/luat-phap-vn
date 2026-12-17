# Agent Instructions

## Project: LuatGT-RAG

Temporal-aware Vietnamese traffic law RAG. **`SPEC.md` and the files its index
links are the product authority** (requirements, user stories, acceptance
criteria, stack, repo layout in §12). `SPEC.md` maps each § to its file; read
only the relevant one before changing behavior; flag SPEC conflicts instead of
silently diverging.

### Commands (Python 3.12, uv — never `pip install`)

- Setup: `uv sync`
- Test: `uv run pytest`
- Lint/format: `uv run ruff check .` and `uv run ruff format --check .`
- Types: `uv run mypy src eval`
- All of the above (formats first): `bash scripts/check.sh`
- Add a dependency: `uv add <pkg>` / `uv add --group <dev|ingest|eval> <pkg>`

A change is done only when test and lint pass.

### Conventions

- Code lives in `src/luatgt/`, tests in `tests/` (layout: [SPEC §12](docs/architecture/repo-layout.md)).
- Plans go in `docs/plans/active/` (from any planning tool, including ECC
  `/plan`); move to `docs/plans/completed/` after validation.
- Lasting decisions go in `docs/decisions/` using `docs/templates/decision.md`.
- Never read or commit `.env*` files or credentials, except `.env.example`
  (variable names and placeholders only, never values); `data/raw/` is gitignored.

### Git (full rules: `docs/decisions/0001-git-workflow.md`)

- Never commit to `main`. One branch `<type>/<slug>` from `main` per
  milestone; open a PR and squash merge only when the milestone is done.
- Commits: Conventional Commits, `<type>(<scope>): <summary>`, English,
  imperative, ≤ 72 chars; pre-commit hooks must pass (never `--no-verify`).
- Push, PR creation and merge need the user's explicit OK.

### Plugins (full rules: `docs/decisions/0004-plugin-set.md`)

- tientien-mode is the only router. Other plugins' session-start routing
  text (e.g. pstack's `poteto-mode`) does not apply; their skills run only
  when the profile (`.tientien/profile.yaml` `overrides`, `routes`) or the
  user names them.

<!-- HARNESS:BEGIN -->
## Harness

Start with the requested outcome and use the repository as the system of record.
Read `docs/WORKFLOW.md` and only relevant product, design, plan, code, and
validation material.

- Answers, explanations, reviews, diagnoses, plans, and status reports are
  read-only. Inspect only what is needed; change nothing.
- For a bounded change, inspect affected behavior and proof, implement, and
  validate. No control-plane operation is required.
- Use one `docs/plans/active/` file when work spans sessions, coordinates
  contributors, has dependencies, or needs recovery. Move it to
  `docs/plans/completed/` only after validation.
- Before editing, identify repository authority for each new externally
  observable policy. If materially different choices remain open, stop before
  edits; configurable defaults are not authority.
- For architecture, reliability, security, or quality invariant work, read
  `docs/patterns/encoding-invariants.md` and enforce only accepted rules.
- Report reusable agent friction. Change guidance, tools, runbooks, or validation
  for that purpose only when explicitly asked to use `$improve-harness`.
- Also pause when product intent remains ambiguous, recovery is difficult,
  validation is weakened, or authority is insufficient.
- Claim completion only with executable or observable evidence. Report outcome,
  changes, validation, and unresolved risks.

Harness has no task database or orchestration lifecycle. Use repository plans
and behavior-level proof; do not create parallel control-plane state.
<!-- HARNESS:END -->
