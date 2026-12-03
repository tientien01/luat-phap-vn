# Execution Plan: tientien-mode v0 (portable core)

Date: 2026-12-01

## Status

Completed 2026-12-04 (step 9 met by the M3 and M4 runs)

## Outcome

`tientien-mode` keeps today's behavior on LuatGT-RAG, but its generic rules
live in a portable core with no LuatGT names, project specifics live in
`.tientien/profile.yaml`, routes name capabilities with a fallback, and a
fresh session runs a real M3 task with it.

## Context

- Design: `docs/plans/completed/tientien-mode-design.md` (sections 4, 5, 10-12, 14).
- Current skill: `.claude/skills/tientien-mode/` (`SKILL.md`, `worker.md`,
  `playbooks/`, `references/`).
- Hook to move: `.claude/hooks/context_budget.py`.
- Rules: `AGENTS.md`, `docs/decisions/0001-git-workflow.md`.

## Scope

In scope:

- Split core / project profile, capability routing, state files, skills
  `explain` `root-cause` `measure`, hooks layout, minimal `tt-doctor`.

Out of scope:

- `tt-start`, `tt-adopt`, roles, Codex adapter, arena, catalog (v1-v3).
- Relaxing the gateguard hook (autonomy change; needs a separate proposal).
- Extracting to its own repo (end of v0, after a second project uses it).

## Approach

One step = one commit, each passing `bash scripts/check.sh`. Step 2 moves
text only, no wording changes, so behavior drift can be diffed.

## Risks And Recovery

- Router split changes agent behavior silently → step 9 fresh-session rerun;
  step 2 is move-only.
- Gateguard denies each first write → one file per call, answer its facts.
- Recovery: each step is one commit; drop the branch to roll back entirely.

## Progress

- [x] 1. Commit design doc and this plan.
- [x] 2. Move generic rules from `SKILL.md` into `core/principles.md` and
  `core/autonomy.md` (move only).
- [x] 3. Move LuatGT specifics into `.tientien/profile.yaml`; core has no
  `SPEC.md` / `uv` / `luatgt` names.
- [x] 4. Capability routing: capability → preferred brick → fallback
  playbook; `SKILL.md` <= 100 lines.
- [x] 5. State files `.tientien/state/{decisions,inbox,friction}.md`; plan
  stays in `docs/plans/active/`.
- [x] 6. Skills `explain`, `root-cause`, `measure` from existing rules.
- [x] 7. Hooks: `context_budget.py` → `hooks/scripts/` + Claude shim;
  session-start state loader with `AGENTS.md` fallback.
- [x] 8. Minimal `tt-doctor` script (router length, referenced paths exist,
  profile valid) wired into `scripts/check.sh`; fails on a planted break.
- [x] 9. Fresh session runs the first M3 task with the new mode; record
  friction. Done after the merge: M3 (PR #16, tag m3) and M4 (PR #19, tag
  m4) ran with the mode, M4 partly in team mode; `.tientien/state/
  friction.md` holds 26 lines from those runs (2026-12-04).

## Decisions

- 2026-12-01: build v0 inside LuatGT-RAG with a portable layout; extract to
  its own repo at the end of v0 (user agreed).
- 2026-12-01: branch `feat/tientien-mode-v0` from `main`; `chore/m2-cleanup`
  (plan move) gets its own PR first (user agreed).
- 2026-12-01 (auto): steps 3 and 4 share one commit — both rewrite the same
  routing table; splitting would mean writing it twice.
- 2026-12-01 (auto): portability check covers `core/`, `SKILL.md` and
  `worker.md` only; playbooks and references keep project names until they
  move (v1+), since they are loaded only on their route.
- 2026-12-01 (auto): step 5 creates only `.tientien/state/friction.md`;
  decisions and parked questions stay in the plan's sections (one home each,
  no duplicate log).
- 2026-12-01 (auto): skills live in `skills/<name>/SKILL.md` inside the
  tientien-mode folder and are reached through router rows, not runtime
  discovery; root-cause now runs before Codex (Codex is its step-5 second
  opinion), since the premise check is cheaper.
- 2026-12-01 (auto): no separate `hooks/claude-code.json` shim in v0;
  `.claude/settings.json` is the Claude shim. The copyable shim comes with
  the repo extraction, when a second project needs it.
- 2026-12-01 (auto): tt-doctor uses PyYAML (already a dev dependency) and
  runs last in `scripts/check.sh`; its planted-break tests caught a real bug
  (hook path regex kept the JSON `\` escape, hidden on Windows).

## Needs your input

- (none)

## Validation

- Focused proof: per-step check in Progress; `tt-doctor` from step 8.
- Integration or end-to-end proof: step 9 fresh-session rerun.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Verified (steps 1-8, `bash scripts/check.sh` green incl. `tt-doctor`):

- Generic rules live in `core/principles.md` and `core/autonomy.md`; project
  specifics in `.tientien/profile.yaml`; `SKILL.md` routes capability →
  brick → fallback.
- Skills `explain`, `root-cause`, `measure`; hooks under
  `hooks/scripts/` with a session-start state loader; `tt-doctor` catches a
  planted break and runs in `scripts/check.sh`.

Limitations:

- Behavior drift after the router split is not yet proven by a real task
  (step 9).
- Playbooks and references still carry LuatGT names (portability check
  covers core, `SKILL.md`, `worker.md` only).
- Gateguard friction (19 denials) unresolved; needs a separate autonomy
  proposal.

Follow-up: step 9 in the first M3 session; then move this plan to
`completed/`.
