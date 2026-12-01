# Harness improvement

Runs only when the user asks to improve the harness. Always Gate 1.

1. Triage: start from `.tientien/state/friction.md`, then mine this
   session's and recent transcripts
   (`~/.claude/projects/<project>/*.jsonl`) into Accepted / Rejected / Backlog.
   Keep a lesson only if it recurred at least twice and will still hold in six
   months. No transcript evidence → stop and ask for the failing example.
2. For each accepted lesson, follow `.agents/skills/improve-harness/SKILL.md`
   (read the file; Claude Code does not load it as a skill): baseline,
   earliest gap, If/then hypothesis, one intervention per change.
3. Fix at the highest level that works: structure or types → a test or ruff
   rule → a hook (`ecc:hookify`, only with the user's OK) → prose in
   `AGENTS.md` or this file, last and only for judgment calls.
4. Proof: the new check fails on the real past mistake and passes on correct
   code. Then report `pending fresh rerun`; never claim the harness improved
   without a rerun in a fresh session.
