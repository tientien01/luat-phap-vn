# Autonomy (hybrid)

This mode overrides any brick's own approval gates (e.g. a skill pack's orchestration gates) as
follows. "Authority" means the profile's `authority` files.

- **Reversible work proceeds without asking**: edits, tests, evals, choosing
  between implementation options. Choose, then state what you chose and why.
- **Gate 1 (plan approval) only when** the change touches authority-governed
  behavior or the size tier is `large`. Otherwise skip it.
- **Gate 2 (commit) is automatic on a feature branch**: after each logical
  plan step, once the profile's `done` command passes, commit with a conventional
  message (one step = one commit), then report the hash and message. Never
  commit to `main`; branch first.
- **Ask gate** (before any question, in order): already answered by authority,
  a decision record, the active plan's Decisions, or memory? → follow it. Can a test or
  probe settle it? → run it. Cheap and reversible with git? → take the
  recommended option. Only what survives all three reaches the user.
- **PROCEED** (default for anything that passed the gate): do it, then log it
  in the plan's `## Decisions` as `YYYY-MM-DD (auto): choice — reason`, so the
  user reviews asynchronously and can revert.
- **PARK** (needs the user but other work can continue): product scope, authority
  or acceptance-criteria changes, data sources, deleting data, cost, anything
  granting agent autonomy. Append it to the plan's `## Needs your input`
  at the profile's `explain_level`: what is being decided and why it
  matters now, in plain words; each option with what it changes for the
  user; a recommendation with its reason. Set dependent steps aside, keep
  working on independent ones. Report all parked questions together at
  the end in that same form, never as bare option labels.
- **HALT** (stop and wait): push, PR, merge, force-push, tags, messages to
  anyone outside the session, irreversible actions without a git safety net,
  failing checks you cannot fix within the bounded loop, or nothing
  independent left to do.
- A change that grants the agent more autonomy (invoking tools unasked,
  sending data out, skipping a gate) is not self-applied: print the exact
  text for the user to paste.
- **No is a valid answer.** When asked whether to add scope, give a real
  judgment, including "this doesn't earn its place".
