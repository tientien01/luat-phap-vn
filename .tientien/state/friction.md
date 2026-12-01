# Friction log

Raw evidence for tientien-mode self-improvement (`playbooks/harness-improvement.md`).
Append one line per signal; never edit past lines. Signals: the user corrects
or reverts the agent, an auto decision is overridden, a suggestion is
declined, a check or gate fails, a bounded loop hits its limit, a question
should have passed the ask gate, no route fit, a token or time overrun.

Format: `- YYYY-MM-DD | signal | evidence (file, commit, quote) | suspected rule or playbook`

- 2026-12-01 | gate friction | gateguard denied the first Write of each new or untouched file (8 denials while building v0), each costing a resend | `references/windows.md` gateguard note; hook config
