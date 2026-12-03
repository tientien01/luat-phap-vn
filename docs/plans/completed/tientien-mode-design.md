# tientien-mode: design handoff

Status: Completed 2026-12-04 as a handoff: built inside this repo by
`tientien-mode-v0.md` and `tientien-mode-modes.md` (both completed). Ideas
not built yet (own repo, `tt-inbox`, later versions) stay here as reference.
Source: chat session 2026-12-01.

## 1. Where we are today

- `tientien-mode` lives in `.claude/skills/tientien-mode/` of LuatGT-RAG:
  `SKILL.md` (router + autonomy), `worker.md` (subagent rules),
  `playbooks/{codex,milestone-ship,harness-improvement}.md`,
  `references/{agents,windows}.md`.
- Runs on ECC (skills/agents like `ecc:orch-*`) + repository-harness
  (`.harness-core/`, `AGENTS.md`, `docs/WORKFLOW.md`) + Codex as second model.
- Already the same shape as pstack's `poteto-mode` (router + playbooks + small
  skills). The valuable, user-owned part is the *policy*: ask gate,
  PROCEED / PARK / HALT, `## Decisions (auto)` log, attack the premise,
  explain the number, bounded 2-round loops, contract protection, `worker.md`.

Problems found:
1. Generic rules and LuatGT-specific rules are mixed (`SPEC.md`,
   `scripts/check.sh`, `uv`, RAG reviewer, M3 arena) → not portable.
2. Hard dependency on ECC skill names (`ecc:orch-*`) → breaks if ECC changes
   or is removed. (ECC churn is a guess, not measured.)
3. Project-scoped install → other projects cannot use it.

## 2. User's goals

- Not tied to any engine, and not a competing engine: a layer that lets a
  developer freely combine engines, skill packs, repos and tools to optimize
  their own project.
- Help people who don't know where to start: from an idea, or in an existing
  repo with no clear next step.
- Solid agent harness, learning from pstack and similar repos.
- Vendor-neutral: works with Claude, Codex, Cursor, Gemini, etc.
- Agents from different vendors can cooperate.
- Many subagents with clear names and roles, well coordinated.
- Dream: agents run autonomously with good quality, and the human still
  understands what was built (developer responsibility). Human focuses on
  important decisions, not micro-managing.

## 3. Positioning

tientien-mode is a **working contract**, not an engine: it decides *who* does
*what*, *when to stop and ask the human*, and *what evidence counts as done*.
*How* is delegated to whatever is installed.

Composable "bricks" (8 layers):

| Layer | Examples |
|---|---|
| Runtime | Claude Code, Codex CLI, Cursor, Gemini CLI, OpenCode, Aider |
| Rules / instructions | `AGENTS.md`, Agent Skills (`SKILL.md`), ruler, rulesync |
| Methodology / skill packs | pstack, superpowers, ECC, spec-kit, BMAD, OpenSpec |
| Tools | MCP servers |
| Orchestration | subagents, git worktrees, claude-squad |
| Memory / state | plan files, decision log, beads |
| Gates | tests, lint, hooks, CI |
| Evals | scenarios, transcripts, rubric |

## 4. Vendor-neutral principles

1. Open formats only: plain Markdown + Agent Skills `SKILL.md`; entry via
   `AGENTS.md`. (Inferred: broad runtime support; not checked per vendor.)
2. State lives in repo files, not vendor memory → any vendor can resume.
3. Gates are scripts/CI; vendor hooks only accelerate.
4. Roles are contracts (input, output, permissions); adapters map them to
   vendor agents.
5. Route by capability with a fallback: router asks for e.g. `tdd-fix`;
   profile resolves to an installed brick; none installed → core playbook.

## 5. Proposed structure

```
tientien-mode/
  SKILL.md               router <=100 lines: classify task -> playbook + risk tier
  commands/              tt-start, tt-adopt, tt-next, tt-inbox, tt-explain, tt-ship,
                         tt-doctor, tt-improve: each its own SKILL.md (section 9)
  CHANGELOG.md           one line per accepted self-improvement (section 10)
  hooks/                 scripts/ + per-vendor shims + git/ (section 11)
  skills/                arena, skeptic, handoff, explain, root-cause, measure (section 12)
  core/
    principles.md        smallest change, verify, attack premise, explain number, guard context
    autonomy.md          ask gate, PROCEED / PARK / HALT, decision log
    ownership.md         human-understanding rules (section 8)
  roles/                 subagent contracts (section 7)
  playbooks/
    start-from-idea.md   idea -> brief -> SPEC skeleton -> milestones
    adopt-repo.md        existing repo -> map, health, next 3 moves
    next.md              "what now?": read state -> 3 ranked moves
    feature.md fix.md refactor.md improve-metric.md
    ship.md resume.md harness-improvement.md
  protocol/
    task-card.md         goal, scope, constraints, authority, done-check, base commit
    report.md            changed, evidence, not verified (<=30 lines)
    state.md             layout of .tientien/
  adapters/
    claude-code.md codex.md cursor.md gemini.md generic.md
  catalog/bricks.yaml    capability -> candidate bricks, when, cost, tried?
  templates/             AGENTS.md.tmpl, profile.yaml, plan.md, decision.md, playbook.md, explain.md
  scaffold/base/         the zero-start skeleton (section 6.1)
  scaffold/stacks/       python-uv, node, ... (fill check.sh, package file, test runner)
  triggers.md            grow-as-you-go trigger -> artifact table (section 6.2)
  scripts/install        symlink into ~/.claude/skills, ~/.agents/skills, ~/.codex/...
  scripts/doctor         detect installed runtimes/bricks -> suggest profile
  evals/                 scenarios/, rubric.md (measure tientien-mode itself)
```

Per project:

```
.tientien/
  profile.yaml   done-command, authority files, stack, enabled bricks,
                 role -> runtime map, autonomy overrides, explain level
  state/
    plan.md        (or pointer to docs/plans/active/)
    decisions.md   auto decisions for async review
    inbox.md       PARKed questions with options + recommendation
    friction.md    self-improvement signals (section 10)
    tasks/<id>.md  task cards, so another vendor can pick work up
```

LuatGT example profile: `done: bash scripts/check.sh`, `authority: SPEC.md`,
`bricks: [ecc, codex]`, RAG route adds `rag-pipeline-reviewer`.

Team-mode additions (section 7.1, v2):

```yaml
mode: solo            # project default; .tientien/state/mode (gitignored) overrides
roles:                # read only in team mode
  lead: claude
  builder: [claude, codex]
  test-author: codex
  skeptic: codex
  scout: claude-haiku
```

- `scripts/tt-run <role> <task-card>`: the only vendor-aware piece. Reads
  `roles:`, runs the vendor's headless CLI in the task's worktree, feeds
  the task card on stdin, and writes the report per `protocol/report.md`.
  Codex: `codex exec -C <worktree> -s workspace-write --json -o <report>
  [--output-schema <schema>] -`; review: `codex review --base <branch>` or
  `--uncommitted`. Claude: `claude -p`. No plugin needed, and either vendor
  can be Lead (Codex as Lead calls `claude -p` the same way).
- `roles/*.md` are the single source; a generator writes
  `.claude/agents/tt-<role>.md` and `.codex/agents/tt-<role>.toml`
  (`name`, `description`, `developer_instructions`, `model`), like pstack's
  one skills tree with a thin per-harness manifest and tool map.
- Which roles get a file (survey of other repos, section 13): most repos
  keep one file per agent, split by job, because each spawned agent needs
  its own permissions (`tools`) and model; roles that exist only inside one
  workflow (pstack's arena judge, superpowers' reviewer template) stay in
  that skill's text.
  - Own file in `roles/`: Scout, Test-author, Builder, Reviewer, Skeptic
    (spawned as subagents, distinct permissions).
  - No file: Lead (the main thread), Explainer (already `skills/explain`),
    Architect and Verifier until missed twice (main thread does them).
  - Role file frontmatter is vendor-free: `name`, `description` (when to
    use), `tools` (read-only | tests-only | write-own-scope | run-only);
    body = job, inputs (task card), output (`protocol/report.md`), limits.
    No `model` in the file: the profile's `roles:` picks vendor and model
    (pstack keeps models in config, not in agent files).
  - Reuse bricks first: when a brick provides the role (e.g. ECC's
    `code-explorer` for Scout, `python-reviewer` for Reviewer), the
    profile may map the role to it; the `roles/` file is the fallback.
- Codex `workspace-write` leaves `.git` read-only (pstack note): Codex edits
  the worktree, Lead or `tt-run` commits.

## 6. Onboarding (people who don't know what to do)

- `start-from-idea` (empty repo): <=5 questions each with a recommended
  answer -> 1-page brief -> SPEC skeleton + milestones M0-M3 -> walking
  skeleton passing the done-command -> `AGENTS.md` + profile.
  Learn from spec-kit, BMAD, ai-dev-tasks.
- `adopt-repo` (existing repo): Scout maps repo + runs tests -> health report
  -> next 3 moves ranked by value/risk -> profile.
  Learn from repository-harness, OpenSpec (delta proposals).
- `next` (mid-work): read plan, inbox, git status, CI -> 3 moves with reasons.

### 6.1 Base scaffold (starting from zero)

tientien-mode ships one minimal, language-neutral skeleton (like
repository-harness's base) that every new project gets from
`start-from-idea`. Only what every project needs on day one:

```
AGENTS.md                 entry point: commands, authority, conventions (from template)
README.md                 what it is, how to run
SPEC.md                   product authority (index; split into docs/ later)
docs/
  decisions/              ADRs (0001 = git workflow)
  plans/active/  plans/completed/
  templates/              decision.md, exec-plan.md
scripts/check.sh          the single done-command (format, lint, test, types)
tests/                    one passing smoke test
.tientien/profile.yaml    + state/ (decisions.md, inbox.md)
.gitignore                incl. .env*, data/raw/
```

The stack adapter (python-uv, node, ...) only fills `scripts/check.sh`,
the package file and the test runner. Everything else stays identical
across projects, so any agent knows where things are.

### 6.2 Grow-as-you-go suggestions

The skeleton stays small; structure is added when the work earns it. The
agent watches the conversation and work, and when a trigger fires it
*suggests* the artifact defined by tientien-mode (name, location,
template), with a one-line reason. The user accepts or declines; declines
are recorded in `decisions.md` so the same suggestion is not repeated.

| Trigger (seen in chat or work) | Suggest |
|---|---|
| A choice with lasting impact was made | `docs/decisions/NNNN-<slug>.md` (ADR) |
| Work spans sessions or has dependencies | `docs/plans/active/<slug>.md` |
| SPEC grows past one screen / a new domain area | split into `docs/<area>/...`, keep SPEC as index |
| Same mistake happened twice | a test, lint rule or hook (harness-improvement) |
| A repeated multi-step procedure | a project playbook in `.tientien/playbooks/` |
| A metric matters (accuracy, latency) | `evals/` with a baseline |
| External data or sources appear | `data/` layout + source manifest, `data/raw/` gitignored |
| Second contributor or CI needed | CI workflow running `scripts/check.sh` |
| User asks "how does X work" twice | Explainer brief in `docs/explain/<topic>.md` |

Rules: suggestions are batched at the end of a reply (max 3), never
interrupt the task; each maps to a template in `templates/`; creating
structure is PROCEED only if the user turned on auto-scaffold in the
profile, otherwise it waits for a yes.

## 7. Subagent roles

| Role | Job | Permissions | Returns |
|---|---|---|---|
| Lead (main thread) | holds plan, talks to human, gates, merges | all; no bulk reading | - |
| Scout | read, trace flows | read-only | summary with `file:line` |
| Architect | decompose, design, name forks | read-only | plan draft |
| Test-author | acceptance tests from SPEC, without reading the implementation | write `tests/` only | failing tests; Builder may not edit them |
| Builder | implement a task card | write in own scope/worktree | diff + check evidence |
| Verifier | reproduce, run checks, failing -> passing | run, no edits | evidence |
| Reviewer | quick same-vendor review | read-only | findings |
| Skeptic | adversarial **cross-vendor** review (pstack interrogate) | read-only | findings, each verified before acting |
| Explainer | walkthrough for the human | read-only | 1-page brief |

Coordination rules: one writer per file (parallel Builders -> separate
worktrees); fan out only independent work, max 3-5 agents; task card in,
report schema out; max 2 review-fix rounds then report both sides and stop;
arena for two viable designs (two Builders, maybe different vendors, one
rubric, graft best parts).

Multi-vendor: assign roles by strength in profile (e.g. `builder: claude`,
`skeptic: codex`, `scout: cheap model`). Vendors talk through
`tasks/<id>.md` + git, never directly. claude-squad/tmux for visible
parallel sessions.

Rules taken from other orchestrators (section 13):
- Done is decided by checks the working agent did not write
  (claw-orchestrator): Test-author's tests and the done command; a Builder
  that edits those tests fails the task.
- Nesting at most 2 levels ("teams of teams", Addy Osmani): Lead may
  start a sub-lead, which may start specialists; 3-5 agents per level,
  one Reviewer per 3-4 Builders; an agent stuck for 3 rounds is stopped
  and its task reassigned. Each level returns a summary, never raw output.

Where Codex works beyond the final review (team mode):
1. Test-author: acceptance tests from SPEC; Claude implements against them.
2. Builder for separable work, in its own worktree; Lead reviews and merges.
3. Per-step Skeptic: `codex review --uncommitted` after each step.
4. Arena on a design fork: one Claude build, one Codex build, one rubric.
5. Lead swap on some milestones (the M3 experiment in `references/agents.md`).

### 7.1 Modes: solo (default) and team

User requirement (2026-12-02): by default tientien-mode works as before,
one Claude agent doing everything (code, tests, checks). The multi-agent
setup above is opt-in, switched on by a command.

| Mode | Who works | Codex |
|---|---|---|
| `solo` (default) | Lead does all roles itself; read-only Scout subagents allowed | none unless the user types a `/codex:*` command |
| `team` | Roles from this section, mapped by `profile.yaml` `roles:` | builder, test-author, skeptic, per the profile |

- Switch: `/tientien-mode team`, back with `/tientien-mode solo`; no argument
  keeps the current mode. In Codex: `$tientien-mode team`.
- One-shot: `/tientien-mode team <task>` runs that task in team mode and
  then returns to the previous mode.
- Persisted in `.tientien/state/mode` (one word, gitignored: a personal
  working choice, not part of the code), so it survives sessions and
  another vendor taking over as Lead on this machine reads the same mode.
  The session start hook prints it; a missing or unknown value falls back
  to the profile's `mode`, then `solo`.
- In solo, when a team trigger fires (large separable task, two failed
  fixes, design fork, branch review before a PR) the agent suggests
  `team` in one line and keeps going solo. It never switches itself:
  a mode change is an autonomy change (section 10 guards).
- Quota fallback (team only): a vendor out of quota hands its roles to the
  other vendor for the rest of the session; independent roles
  (test-author, skeptic) then run in a fresh-context subagent of a
  different model, and their output is labelled "not cross-vendor
  checked" with a cross check queued in `inbox.md`. Both out → HALT;
  state is already in files and git.

## 8. Autonomy with human understanding

- Risk-tiered comprehension gate: small diff none; large or SPEC-touching
  diff -> Explainer brief before ship: what changed, why, the 3 code places to
  read, risks, rollback.
- Optional teach-back: agent asks 2 "what happens if X changes?" questions;
  wrong answer -> re-explain. Toggle in profile.
- Explain level in profile: `fresher | junior | senior`.
- Decision log + inbox -> human reviews decisions in ~10 min/day instead of
  watching agents.

## 9. Command suite (not just `/tientien-mode`)

tientien-mode is a family of small skills sharing `core/`, not one command.
Each is its own `SKILL.md`, so any runtime that loads Agent Skills can call
it (slash command in Claude Code, `$name` or prompt elsewhere; mapping in
`adapters/`). The router `tientien-mode` stays the default entry and calls
the others itself.

| Command | Does |
|---|---|
| `tientien-mode` | router: classify task, set tier, pick playbook |
| `tt-start` | start-from-idea + base scaffold (6, 6.1) |
| `tt-adopt` | adopt an existing repo (6) |
| `tt-next` | "what now?" -> 3 ranked moves |
| `tt-inbox` | review PARKed questions and auto decisions in one pass |
| `tt-explain` | Explainer brief / teach-back on a diff, file or topic (8) |
| `tt-ship` | milestone ship playbook |
| `tt-doctor` | detect runtimes/bricks, validate profile and state files |
| `tt-improve` | self-improvement review (10) |

Names are placeholders; keep the set small and add a command only when a
playbook is used often enough to deserve a direct entry.

## 10. Self-improvement

tientien-mode is assumed imperfect. It learns from use and proposes changes
to itself; the user decides.

Capture (passive, cheap, always on):
- Every run appends friction signals to `.tientien/state/friction.md`:
  user corrections ("không phải vậy", reverted changes), overridden auto
  decisions, declined suggestions, gate or check failures, bounded loops
  that hit their limit, questions that should have passed the ask gate,
  routes where "nothing fit", token/time overruns.
- One line each: date, signal, evidence (file, commit, quote), suspected
  rule or playbook.

Review (proposed by the agent, or user runs `tt-improve`):
- Trigger: end of a milestone, or the same signal seen twice, or N
  sessions since the last review. The agent says so in one line and waits.
- Triage into Accepted / Rejected / Backlog; accept only lessons seen at
  least twice that will still hold in six months.
- Each proposal: problem + evidence, the smallest change, level of fix
  (test/lint/script > hook > playbook text > core rule), expected effect,
  how to measure it.

Apply (only on the user's yes):
- Project-specific lesson -> `.tientien/` of that project.
- Seen in two projects -> promote to the tientien-mode repo (core,
  playbook, trigger or template), as one versioned commit with a CHANGELOG
  line.
- Proof: the new check fails on the past mistake and passes on correct
  work; rerun the related `evals/` scenario; report "pending fresh rerun"
  until a fresh session confirms.
- Rollback: every change is one commit; a change that makes a later
  review worse is reverted.

Guards: changes that grant the agent more autonomy are never self-applied
(the agent prints the text for the user); rules may also be removed, not
only added (a rule unused for a long time is proposed for deletion); the
router `SKILL.md` stays <=100 lines, so growth goes to playbooks.

## 11. Hooks

Hooks are sensors and thin guards, never the home of a rule. The rule lives
in a script; a hook is a per-vendor shim that calls it.

Why not central: hook support differs per vendor (Claude Code rich; Codex
needs trust; Cursor/Gemini differ; inferred, not checked per vendor), so
rules inside hooks would tie tientien-mode to one vendor. Prose-blocking
hooks are costly: in the 2026-12-01 session the gateguard hook denied a
first Write, forcing a 4-fact answer and a full resend (one extra turn).

```
hooks/
  scripts/          real logic, runnable standalone (bash/python)
  claude-code.json  shim: Claude event -> script
  codex.md, cursor.json, ...  shims per vendor
  git/              pre-commit, pre-push: the vendor-neutral hook layer
```

Rules:
1. Every hook has a non-hook fallback (git hook, CI, or an `AGENTS.md`
   line). With all hooks off, tientien-mode still works, only slower or
   less automatic.
2. Hooks only for machine-checkable things; judgment stays in playbooks.
3. Blocking hooks are installed only with the user's OK (autonomy change).

Hooks worth having, by value:

| Hook | Event | Does | Fallback |
|---|---|---|---|
| State loader | session start | inject plan, inbox count, router hint (like pstack's routing hook) | `AGENTS.md` says read `.tientien/state/` |
| No-go guard | before tool call | block `.env*` reads and HALT actions (push, merge, force-push) | runtime permissions + branch protection |
| Fast pre-commit | git pre-commit | format/lint, no secrets | CI runs `scripts/check.sh` |
| Friction sensor | turn/session end | auto-append machine-visible signals to `friction.md`: check failures, reverts, bounded loop hit, context over budget | agent logs per playbook |
| Context budget | turn end | warn past threshold (exists, 400k) | token-budget rule |

The friction sensor feeds section 10: machines catch signals the agent
forgets to log. "User corrected the agent" stays agent-logged.

Avoid: prose-blocking hooks on every write (gateguard style), hooks that
call a model (slow, costly), several hooks doing one job. Hooks are one rung
of the section 10 fix ladder: test/lint > hook > playbook text. First
candidate for a `tt-improve` proposal: relax gateguard (friction seen at
least twice: `references/windows.md` and the 2026-12-01 session).

## 12. Skills

In the Agent Skills format, commands and skills are the same `SKILL.md`;
the difference is who invokes them. Commands (section 9) are user-invoked.
Skills are model-invoked techniques loaded only when needed (like pstack's
`arena`, `interrogate`, `how`/`why`), keeping the router small.

A skill exists only if all three hold:
1. A technique reused by at least 2 playbooks.
2. No installed brick does it well (otherwise route to the brick).
3. It belongs to tientien-mode's own value: coordination, policy, or
   human ownership of the code.

Initial candidates:

| Skill | Why it is tientien-mode's own |
|---|---|
| `arena` | N parallel attempts across **vendors**, one rubric, graft best parts (pstack's arena is single-runtime) |
| `skeptic` | adversarial cross-vendor review; every finding verified before acting |
| `handoff` | write task cards and reports per `protocol/` so another vendor can take over |
| `explain` | Explainer brief and teach-back (section 8) |
| `root-cause` | attack the premise: after two failed fixes, write the shared assumption down and test it |
| `measure` | explain the number: baseline first, one change per measurement, keep or revert |

Not skills: TDD, language-specific review, debugging, planning (bricks
like superpowers, ECC, pstack do them; route there); the ask gate and
PROCEED / PARK / HALT (always on, so they live in `core/`).

Four layers: `core/` (always loaded, very short), `commands/` (user
calls), `skills/` (model loads, ~6), `playbooks/` (steps). Hard cap:
about 15 commands + skills in total; adding one goes through `tt-improve`.

## 13. Repos to learn from

| Repo | Idea to take | Verified this session |
|---|---|---|
| poteto/pstack (+ michael-denyer/pstack-claude) | router + principles, arena, interrogate, show-me-your-work, per-harness pre-translation | yes (README only) |
| obra/superpowers | brainstorm -> plan -> subagent-driven dev, mandatory skill triggers, systematic debugging | yes |
| github/spec-kit | spec -> plan -> tasks, agent-agnostic, project "constitution" | no (memory) |
| Fission-AI/OpenSpec | delta change proposals for brownfield | no (memory) |
| bmad-code-org/BMAD-METHOD | named roles, story files as handoff | no (memory) |
| snarktank/ai-dev-tasks | tiny PRD -> tasks -> one at a time | no (memory) |
| humanlayer/12-factor-agents | own your context, human contact as a tool call, small focused agents | no (memory) |
| steveyegge/beads | git-backed task graph as shared agent memory, decay of old tasks | yes |
| smtg-ai/claude-squad | parallel Claude/Codex/Gemini/Aider, one worktree each | yes |
| intellectronica/ruler, dyoshikawa/rulesync | one rule source -> every vendor's config; CI drift check | yes (indexes) |
| hoangnb24/repository-harness | repo onboarding, docs-first, progressive disclosure | in use |
| walkinglabs/awesome-harness-engineering | index of more bricks | yes |
| pstack-claude `poteto-mode/references/codex-tools.md` | per-harness tool map (`Agent` -> `spawn_agent`, `AskUserQuestion` -> `request_user_input`, worktree by hand); role -> model sheet `pstack-models.md`. Its arena/interrogate do not call Codex from Claude | yes (2026-12-02) |
| Enderfga/claw-orchestrator | done = checks the agent did not write; cross-engine fan-out; planner/executor on different engines; fallback engine at usage limit; spend cap over the delegation tree | yes (README, 2026-12-02) |
| addyosmani.com "Code Agent Orchestra" | teams of teams; 3-5 agents, 1 reviewer per 3-4 builders; kill after 3 stuck rounds; file handoffs | yes (2026-12-02) |
| Codex CLI 0.171 (developers.openai.com/codex) | `codex exec` (`-s`, `--json`, `-o`, `--output-schema`, `-C`, `--worktree`, `resume`), `codex review --base/--uncommitted/--commit`, subagents in `.codex/agents/*.toml`; `codex mcp-server` removed | yes (`--help` locally; not run) |
| ECC (installed, 72 `agents/*.md`) | one file per job (`code-explorer`, `architect`, `*-reviewer`); frontmatter `name`, `description`, `model`, `tools` | yes (local, 2026-12-02) |
| wshobson/agents, VoltAgent/awesome-claude-code-subagents | one specialist per file, grouped by plugin/category; `name`, `description`, `model` (`tools` in VoltAgent) | yes (one sample each, 2026-12-02) |
| BMAD-METHOD agent files | one persona per skill folder (`bmad-agent-<name>/SKILL.md` + `customize.toml`); adopted in place, not spawned | yes (one sample, 2026-12-02) |
| superpowers prompt templates, spec-kit commands | no agent files: fill-in prompt templates dispatched to a general-purpose subagent; spec-kit generates per-assistant command files (`AGENT_CONFIGS`) | yes (one sample each, 2026-12-02) |
| Conductor, vibe-kanban, Agent Orchestrator (augmentcode list) | UI over one worktree per task with Claude Code + Codex; rules unchanged | index only |

## 14. Roadmap (LuatGT M3 as testbed)

Rule: add a feature only after missing it **twice** in real work.

- v0: split portable core from LuatGT specifics; `profile.yaml`;
  `scripts/install`; works on Claude Code + Codex; start the friction log
  (10) from day one so later reviews have evidence; hooks layout (11) with
  state loader, no-go guard and git pre-commit. Friction sensor in v1.
- v1: solo/team modes (7.1: switch, state file, hook line, role table);
  role files + per-vendor generator, `tt_run.py` (Codex sandbox per role
  level) and `tt_guard.py` (post-run diff check, any vendor) (done early,
  user request 2026-12-02);
  base scaffold (6.1) + `start-from-idea`, `adopt-repo`, `next`,
  `inbox`, grow-as-you-go triggers (6.2).
- v2: `roles/` + per-vendor generator, `scripts/tt-run`, `protocol/` (task
  card, report), Claude + Codex adapters; Codex as Test-author and Builder;
  skills `handoff`, `skeptic`, `arena`; run the M3 arena experiment.
  (`explain`, `root-cause`, `measure` can start in v0 from existing rules.)
- v3: `catalog/bricks.yaml`, `doctor`, capability routing. Done early
  (user request 2026-12-02, before the "missing it twice" rule fired: the
  router named ECC skills directly): `catalog/bricks.yaml` (capability →
  candidates, `start`, `second_model`, brick notes, host terms),
  `adapters/claude-code.md`, `adapters/codex.md` (from
  `playbooks/codex.md`), router rows as `cap:<id>`; tt-doctor now scans
  references and playbooks too and fails on brick names, host terms and
  unknown capabilities. Not yet: catalog `when`/`cost`/`tried?` fields,
  runtime detection, adapters for other hosts.
- v4: `evals/` to measure tientien-mode before claiming it is better.

## 15. Open questions / risks

- Where the tientien-mode repo lives (own repo recommended).
- Agent Skills support per runtime (Cursor, Gemini) not verified.
- pstack/superpowers skill sources not read; pstack DeepWiki page failed (429).
- No quota query on either vendor: exhaustion is seen only as an error.
- Unknown whether `/codex:transfer` works once Claude is already out of quota.
- `codex exec` not yet run here; this machine uses Windows sandbox
  `elevated`. Codex `multi_agent_v2` is off locally (`multi_agent` deprecated).
- Unverified whether Codex passes `$tientien-mode team` arguments the way
  Claude Code passes `$ARGUMENTS`.
- Risk: meta-tooling eats LuatGT time; the "missing twice" rule guards it.
