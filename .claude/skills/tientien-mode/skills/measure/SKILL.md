---
name: measure
description: Explain the number. Use when improving a metric (accuracy, recall, latency, cost) or claiming one option is better. Baseline first, one change per measurement, keep or revert.
---

# Measure

1. Fix the yardstick before changing anything: the metric, the dataset or
   workload, the command that produces it, and the seed. Commit it.
2. Baseline: run it on the current code; record value, run count and spread.
3. One change per measurement. Rerun the same command.
4. Keep the change only if it beats the baseline by more than the spread;
   otherwise revert it. Log each try in the plan's Decisions:
   `change → before / after (n runs) → kept | reverted`.
5. Stop when the target is met, or after three tries in a row that do not
   help; then report and move on.

Every reported number states its baseline, n, and what limits it (small
dataset, one seed, synthetic data). No baseline, no "better" claim.
