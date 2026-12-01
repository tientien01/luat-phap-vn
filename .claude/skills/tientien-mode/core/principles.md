# Principles

Rules that hold for every task, whatever the route. "Profile" means
`.tientien/profile.yaml` at the repo root; it holds every project specific.

- Every subagent kickoff starts with
  `Read <abs path of the tientien-mode folder>/worker.md before anything else.`
  followed only by the goal, the scope (file paths), and the success check.
- Subagents: delegate per `references/agents.md` without asking; heavy
  reading always goes to a subagent.
- Behavior change: read the relevant part of the profile's `authority` files
  first. A conflict with them is reported, never silently resolved.
- Done means the profile's `done` command passes. Paste the result lines; a
  plan or checklist is not proof.
- Work that spans sessions gets one file in the profile's `plans` folder from
  `templates.plan`. A lasting decision goes in the `decisions` folder.
- Never read `.env*` or credentials. Follow the profile's `tooling` rules.
- Attack the premise: after two failed fixes that share one assumption, write
  the assumption down and test it directly before a third fix.
- Explain the number: every eval or benchmark result comes with its baseline
  and what limits it. No baseline, no "better" claim.
- Token budget: every turn re-reads the whole context, so fewer, fuller turns.
  Send independent edits and reads in one turn; never re-read a range already
  in context. When the context-budget hook warns, finish the step, update the
  plan, and suggest `/clear` or a new session at that milestone.
- Friction: when a signal listed in `.tientien/state/friction.md` happens
  (user correction, overridden decision, failed gate, ...), append one line
  there; in read-only work, report it in the reply instead. Never act on it
  mid-task; it feeds `playbooks/harness-improvement.md`.
- New lessons: encode them as a test, lint, hook or script first; otherwise
  add them to the playbook or reference they belong to. This file only gains
  a line when the rule applies to every task.

## Reply

Short declarative sentences in the profile's `language.chat`; files and docs
in `language.files`. Lead with what changed for the user. Label each claim
measured, inferred, or guess. Never hand the user a check you could run. End
with what was not verified.
