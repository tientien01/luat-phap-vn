# 0003 Use tientien-mode as a plugin, not a copy in this repo

Date: 2026-12-17

## Status

Accepted

## Context

tientien-mode started inside this repo under `.claude/skills/tientien-mode/`
(PRs #13–#17) and later moved to its own repository,
`tientien01/tientien-mode`, installed as a Claude Code plugin. Both copies
were active: the repo copy ran the SessionStart, Stop and UserPromptSubmit
hooks from `.claude/settings.json`, and the plugin (0.1.0) ran its own.
The plugin has since reached 0.3.0 plus v0.4 (work types, spec-driven flow,
profile `schema`), so the two copies followed different rules.

## Decision

Use only the plugin. Remove the repo copy, its hooks in
`.claude/settings.json`, its five tests and the `doctor.py` step in
`scripts/check.sh`. Upgrade `.tientien/profile.yaml` to v0.4
(`schema: 1`, `stack`). Regenerate the role agents in `.claude/agents/` and
`.codex/agents/` with the plugin's `gen_roles.sh`; they now inline the
worker rules instead of pointing at a file in this repo.

`ponytail` is not in the plugin's brick catalog, so it leaves `bricks` and
its skills move to a project row in `routes`.

## Alternatives Considered

1. Keep the repo copy and sync it from the plugin by hand: two sources of
   truth, which is how they drifted.
2. Keep both: two sets of hooks and rules that disagree.

## Consequences

Positive:

- One version of the rules, updated with `claude plugin update`.
- Less harness code and fewer tests in this repo.

Tradeoffs:

- `scripts/check.sh` no longer checks the profile; run the plugin's
  `tt_check.sh` after a plugin update or profile edit.
- A machine without the plugin gets no tientien-mode hooks; CI never used
  them.

## Follow-Up

- Add a `ponytail` brick to the plugin catalog if the routing row proves
  useful.
