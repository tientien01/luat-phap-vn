# Principles

Rules that hold for every task, whatever the route.

- Every subagent kickoff starts with
  `Read <abs path of the tientien-mode folder>/worker.md before anything else.`
  followed only by the goal, the scope (file paths), and the success check.
- Subagents: delegate per `references/agents.md` without asking; heavy
  reading always goes to a subagent.
- Behavior change: read the relevant `SPEC.md` section first. A SPEC conflict
  is reported, never silently resolved.
- Done means `bash scripts/check.sh` passes (it formats, then runs ruff,
  pytest and mypy). Paste the result lines; a plan or checklist is not proof.
- Work that spans sessions gets one file in `docs/plans/active/` from
  `docs/templates/exec-plan.md`. A lasting decision goes in `docs/decisions/`.
- Never read `.env*` or credentials. Never use `pip install`; use `uv add`.
- Attack the premise: after two failed fixes that share one assumption, write
  the assumption down and test it directly before a third fix.
- Explain the number: every eval or benchmark result comes with its baseline
  and what limits it. No baseline, no "better" claim.
- Token budget: every turn re-reads the whole context, so fewer, fuller turns.
  Send independent edits and reads in one turn; never re-read a range already
  in context. When the context-budget hook warns (> 400k), finish the step,
  update the plan, and suggest `/clear` or a new session at that milestone.
- New lessons: encode them as a test, lint, hook or script first; otherwise
  add them to the playbook or reference they belong to. This file only gains
  a line when the rule applies to every task.

## Reply

Short declarative sentences in Vietnamese; files and docs in English. Lead with
what changed for the user. Label each claim measured, inferred, or guess. Never
hand the user a check you could run. End with what was not verified.
