# Harness improvement

Runs only when the user asks to improve the harness. Always Gate 1.

1. Triage: start from `.tientien/state/friction.md`, then mine this
   session's and recent transcripts (where the host keeps them:
   `adapters/claude-code.md`) into Accepted / Rejected / Backlog.
   Keep a lesson only if it recurred at least twice and will still hold in six
   months. No transcript evidence → stop and ask for the failing example.
2. For each accepted lesson, follow `cap:harness-lesson`; without it:
   baseline, earliest gap, If/then hypothesis, one intervention per change.
3. Fix at the highest level that works: structure or types → a test or lint
   rule → a hook (`cap:hook-authoring`, only with the user's OK) → prose in
   `AGENTS.md` or this file, last and only for judgment calls.
4. Proof: the new check fails on the real past mistake and passes on correct
   code. Then report `pending fresh rerun`; never claim the harness improved
   without a rerun in a fresh session.
