# 0006 Codex as test-author and skeptic

Date: 2027-01-02

## Status

Accepted. Amends the codex part of [0004](0004-plugin-set.md); the codex plugin
stays disabled.

## Context

Codex was removed on 2026-12-07 when its subscription lapsed, and every checking
role moved to Claude. The user has a subscription again and asked which split
between the two vendors works best.

## Decision

- Codex: `test-author` and `skeptic`. Claude: lead (writes the code), `reviewer`
  and `scout`.
- Codex reports findings and never rewrites Claude's code. A finding changes
  nothing until the lead has reproduced it.
- The profile's `data_consent` lists `openai`, so project code may be sent to
  OpenAI. `eval/data/drafts-real/` (real users' questions) is in `.gitignore`,
  because the launcher leaves ignored files out of the copy Codex reads.
- Roles run through the Codex CLI (`tt_run.sh`), not the plugin.

The user agreed to the proposal as a whole and gave no separate reason.

## Alternatives Considered

1. Skeptic only: least quota, but tests and code then come from one vendor.
2. Codex as reviewer too, as before 2026-12-07: more quota on medium work, and no
   Claude reviewer beside it. The sources below favour one reviewer of each.
3. Codex writes, Claude reviews: 89.7% of problems solved, against 91.4% for
   Claude alone (first source).

## Consequences

Positive:

- High-risk work is checked by two vendors, before and after the code.

Tradeoffs:

- Code goes to a second company.
- Test cards must name exact behavior; vague ones cost extra rounds in M3 to M6a.
- No source measured the test-author role by itself. That part rests on the
  argument that two vendors are less likely to misread a spec the same way.

## Sources

Read 2027-01-02. The two papers used older models than ours.

- [Cross-Model LLM Code Review](https://arxiv.org/pdf/2607.21656): Codex rewriting
  Claude's drafts lowered the pass rate from 91.4% to 82.8% (116 problems).
- [When Does a Second Model Help?](https://arxiv.org/pdf/2610.01471): one reviewer
  of each vendor found 56.7% of planted errors, two of the same 42.7%. One author,
  not peer reviewed.
- [JetBrains](https://blog.jetbrains.com/research/2026/12/multi-code-review/):
  +11.1 points against +6.3 on hard tasks with the two strongest models, only with
  a simulated perfect filter for bad comments; no gain without it or on simple tasks.

## Follow-Up

- Revisit after about five Codex reviews, if none found a real defect that the
  Claude reviewer missed.
