# Adapter: Codex (second model and role runtime)

Read before any Codex call. The policy for any second model is in
`references/agents.md` (Second model); this file holds the Codex specifics.

- Data: Codex runs on the user's ChatGPT subscription. The user approved
  sending this repo's diffs to OpenAI for review, rescue and roles (never
  `.env*` or credentials).
- Plugin commands (catalog brick `codex`): the model cannot invoke slash
  commands, so ask the user to type `/codex:review --base main --background`
  (`cap:branch-review`) or `/codex:adversarial-review <focus>`
  (`cap:adversarial-review`). `codex:codex-rescue` is an agent the model
  may start with `--fresh`, diagnosis only, edit nothing (`cap:rescue`);
  for `cap:arena-build` ask the user first, every time, and run it in its
  own worktree.
- Roles: a role mapped to `codex` in the profile starts through
  `scripts/tt_run.py <role> <card>`, never a bare `codex exec`: it sets the
  sandbox from the role's level and the model and effort from the profile.
  `scripts/gen_roles.py` writes `.codex/agents/tt-<role>.toml`.
- Background: start the companion with `--wait` inside a background shell
  call (`adapters/claude-code.md`) and keep working until its completion
  notice. Never `task --background` (detached worker) on Windows.
  `/codex:review --background` is fine: the companion ignores the flag for
  reviews, and the command itself uses a background shell call.
- Availability: the first time a session needs Codex, check readiness
  (`/codex:setup`). Not installed or not logged in → note "Codex
  unavailable" and continue with the other vendor.
- Hand-over: when Claude is out of quota, the user can open Codex in the
  repo as Lead and resume from the active plan, or run `/codex:transfer`
  while Claude still answers.
