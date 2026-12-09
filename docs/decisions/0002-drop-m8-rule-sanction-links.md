# 0002 Drop M8 rule–sanction links

Date: 2026-12-09

## Status

Accepted

## Context

M8 (roadmap §13, stretch) would link about 50 penalty-decree violations to
the law Article each one breaks (`ref_type = 'sanctions_rule'`, chunking
§5.5), so answers could carry a **Rule** [law] and a **Penalty** [decree]
section (US-09). It needs 1–2 hours of manual link review and is measured by
the E4b ablation row "on group D dual-citation questions" (evaluation §11.3).

Stored runs (no LLM calls, 2026-12-09) show:

- The eval set (`luatgt-temporalqa-v2`) has **0** questions whose gold needs
  both a law and a decree: groups A–C gold is decree-only (231), group D is
  law-only (53), group E has none (32). The "group D dual-citation subset"
  US-09 names does not exist.
- Group D law citations are already near ceiling: the gold law is cited in
  E4 dev 20/20, E11 dev 32/35, E11 test 18/18, E12 test 18/18 (served; group
  D citation recall 0.94).

## Decision

M8 is not built. US-09, E4b and `src/luatgt/ingest/link_rules.py` stay
unbuilt; the stretch sections remain in the SPEC as design, marked dropped.

## Alternatives Considered

1. Build M8 with ~25 behaviors and write ~20 new dual-citation questions so
   E4b measures something: most work, gives an ablation row.
2. Build only B1–B4 to report link precision, without serving the links.

## Consequences

Positive:

- No manual review, no new questions, no Azure spend on M8.
- The served system (E12) and its reported numbers are unchanged.

Tradeoffs:

- Answers to "what rule does X break and what is the fine" cite the law only
  when retrieval happens to surface it.
- No rule–sanction link precision number (§11.2 stretch metric).

## Follow-Up

- Revisit only with a dual-citation question set; without one, E4b cannot
  show a gain.
