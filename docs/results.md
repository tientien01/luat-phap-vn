# Evaluation results

Full results behind the summary in the [README](../README.md): every
configuration, 95% bootstrap confidence intervals, paired comparisons, and
what the numbers do and do not show. Metric definitions and configurations:
[docs/product/evaluation.md](product/evaluation.md) (SPEC §11).

## Latency on Azure

Measured on Azure, 2026-12-07 (`eval/bench_api.py`; SPEC §1.5 targets):

| Measure | Result | Target |
|---|---|---|
| Cold start: replica wake (health 200), 5 runs | p50 31.6 s, max 32.1 s | — |
| Cold start: first answer (wake + first ask) | ≈ 42–44 s | ≤ 60 s ✅ |
| Warm answer, 20 dev questions, non-streamed (E12) | p50 6.2 s, p95 7.7 s, max 8.7 s | ≤ 8 s ✅ |
| Same, before E12 (E9, M6b) | p50 14.2 s, p95 15.8 s | ≤ 8 s ❌ |

Latency: the CPU reranker was the main cost (30 candidates ~15 s on 2
vCPU, measured locally). E12 reranks 10 instead, which brings warm p95 on
Azure from 15.8 s to 7.7 s (2026-12-08, `eval/bench_api.py warm --n 20`).
E12 trades a little group D law-citation recall (−0.06 [−0.17, 0.00] on
test, same sign on dev) for that. The demo serves E12 with the answer-v2
prompt (deployed with PR #32). The first visit after idle shows "waking up
the server" (US-08) for about 30 s.

### By stage, with the agent (2026-12-27)

`eval/bench_api.py stages` on the deployed API (0fb5fe9, 2 vCPU), dev
questions, one at a time. Fast path: 20 questions of groups A and B, of which the
router sent 3 to the agent, so n = 17. Agent: an earlier run of 18 questions, 11
of them answered by the agent.

| | Fast path (n = 17) | Agent (n = 11) |
|---|---|---|
| p50 / p95 / max | 6.5 s / 8.0 s / 8.3 s | 11.6 s / 19.1 s / 20.1 s |
| Target p95 | ≤ 8 s: at the limit (8.01 s, interval 7.3 to 8.3) | ≤ 30 s ✅ |
| Fallbacks | – | 0 of 11 |

| Fast path stage | Mean | Share of the time |
|---|---|---|
| Rerank | 2.19 s | 33% [31%, 36%] |
| Understand the question (LLM) | 2.05 s | 31% |
| Write the answer (LLM) | 1.87 s | 28% |
| Retrieve | 0.17 s | 3% |
| Retry after a failed check (1 of 17) | 0.12 s | 2% |

On the agent path `lookup_violation`, which includes its rerank, takes 3.99 s
(31%); model calls, the router and the network take 9.04 s (69%).

**M10 gate (SPEC §13: rerank at least 30% of p95): met, narrowly.** Rerank is 33%
of all time and 35% of the four slowest answers; the slowest one, with a retry,
has 23%. With no rerank at all the p95 of these answers would be 5.4 s, so that is
the most a smaller reranker can save. An earlier run on 7 questions gave a p95 of
8.6 s and the same 33%.

## Smaller reranker (M10, 2027-01-02)

Could a model a quarter of the size replace `bge-reranker-v2-m3`? Two finalists ran
through the whole system on the 145 v3 test questions: lupe
(`lupe-multilingual-reranker-small`, ready-made, 141M) and seed 2, lupe after we
trained it on bge's scores. The rule, the thresholds and the script
(`eval/rerank_choice.py`) were committed before the runs.

**Result: bge stays. Both small models scored about the same as it in this test, at a
third of the rerank time, but the 40 questions with totals do not prove them
non-inferior.**

| Test, one run each (2027-01-02, `ededb24`) | bge (served) | lupe | seed 2 | Rule |
|---|---|---|---|---|
| Fine accuracy, A to C (n=76) | 0.974 | 0.974 | 0.974 | |
| minus bge, lower bound | | 0.000 | 0.000 | above −0.05: both meet it |
| Total fine accuracy, F (n=40) | 32 right | 33 right | 33 right | |
| minus bge, lower bound | | +0.025, **−0.051** | +0.025, **−0.104** | above −0.05: **neither** |
| Refusal, E (n=11) | 1.00 | 1.00 | 1.00 | at least 0.90: both |
| Rerank time against bge | 1.00 | 0.31 | 0.30 | at most 0.50: both |

Lower bound: one-sided 95%, resampling clusters of questions that share a provision.

- **The group F check has little power with one run of 40 questions.** Three repeats
  of one bge configuration on dev (an older prompt: 38, 36 and 37 right) fail the same
  rule against each other once per pair, in the direction of the lower score. So "not
  proven" is not "worse". Three pairs illustrate this; they do not measure the power.
- Lupe's bound looks like a near miss but is not: it depends on the random draws
  (1,000, fixed seed). With 200,000 draws it is −0.061, seed 2's −0.111.
- Every A to C question got the same verdict from all three models. On F, 7
  questions differ between lupe and bge and 5 between seed 2 and bge, in both directions.
- **Training improved the ranking; no gain in the answers was seen.** Seed 2 and lupe
  both have 33 of 40 on F but differ on 4 questions, so they are not shown to be equal
  either. On dev, seed 2 puts the right
  passage first for 0.916 of 155 questions, lupe 0.871, bge 0.923. All have it in
  the top 5 for 0.987, and the answer model reads all five. Seed 2 was the best of 3
  seeds on that split; their mean is 0.905.
- Seed 2 refused one answerable question that the others answered, wrongly (A047).
  Both small models miss the citation of one of 18 rule questions (D009) that bge
  finds; lupe finds one in group B that bge misses (B057).
- Time is a ratio from 8 questions on a laptop with 2 threads, not from Azure.
- The reference gives 32 of 40 on F; the M9a run had 34 with an older prompt. Runs
  differ by this much.

**What is served instead (decision 0007, chosen after these results): lupe for simple
questions, bge for every question routed to the agent.** The rule above did not choose
this, and no test run covers the mix. On dev, as wired in the API:

| Dev | bge everywhere | Served mix |
|---|---|---|
| Fine accuracy A, B (n = 71, 57) | 70, 54 | 70, 55 |
| Fine accuracy C (n = 27) / total F (n = 40) | 26 / 37 | 26 / 37 |
| Refusal E (n = 21) | 21 | 21 |

Most answers come from the cached model replies of the earlier dev runs, so this checks
the wiring and adds no new evidence on quality. Runs: `A41-served-agent-dev-20270102T041644Z`,
`A41-served-fast-dev-20270102T041644Z`.
**Measured on the deployed API** (`bc28b8b`, 2 vCPU, `eval/reports/stages-20270102.json`):

| Azure, `bench_api.py stages` | Before, 2026-12-27 (n = 17) | After, 2027-01-02 (n = 17) |
|---|---|---|
| Rerank, mean | 2.19 s (33%) | 0.89 s (18%) |
| Fast path p50 / p95 / max | 6.5 / 8.0 / 8.3 s | 5.3 / 5.9 / 6.3 s |

Rerank takes 0.41 of its old time, not the 0.31 measured on a laptop. The two days are
single runs of the same script, and the model calls vary too, so only the rerank row is
the change's own effect. Understanding the question is now the largest part (2.04 s,
41%). The agent keeps bge: p50 10.6 s over 6 questions, no fallback. Memory peaked at
2.6 GB of 4 GB.

Runs: `A41-test-20270102T025046Z`, `A41-lupe-test-20270102T031155Z`,
`A41-distill-2-test-20270102T032808Z` (with the verdict, `m10-choice.json`).

## Realistic questions (2026-12-28)

40 questions worded the way people type them, written by a subagent that saw no
code, law or benchmark. They are kept apart from the benchmark and are not
published. 20 were open while faults were fixed; 20 stayed sealed until the code was
frozen. Expected answers come from the law text and were fixed before the run.

| Sealed questions right, of 20 | Before (`c8a2ad8`) | After (`ddda125`) |
|---|---|---|
| Two graders, system names hidden | 9 or 10 | 13 |

- Small sample, one run each: the difference is not significant (sign test
  p = 0.22 to 0.38). Read it as kinds of failure, not as a rate.
- The graders are two AI models that agreed on 39 of 40 verdicts; no human checked
  them. The questions are AI-written too.
- Far below the benchmark scores: everyday wording is harder than the benchmark.
- Remaining faults: refusing questions the law covers, a similar but wrong Clause
  in the agent, and comparing two people read as comparing over time.
- The open 20 went from 10 to 17, but the fixes were tuned on them.

## Benchmark

Benchmark `LuatGT-TemporalQA` v2 (`eval/data/luatgt-temporalqa-v2.jsonl`,
[on HuggingFace](https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA),
CC BY 4.0): 316 human-reviewed questions (A current fines 106, B point-in-time
85, C cross-period 40, D rules 53, E traps 32; 66 written by hand in spoken
Vietnamese), split dev 211 / test 105 by provision family. The 179 v1
questions are unchanged inside it. Pinned "today": 2026-12-02.

## v3 test: agent (M9a)

Benchmark v3 is v2 plus group F: 80 questions that name 2 to 4 violations and
ask for the total penalty (dev 40, test 40). `/api/ask` routes groups C and F
to a tool-calling agent and the rest to E12 (SPEC §17). Three model
configurations, E11 and E12 ran once each on the 145 test questions on
2026-12-25, commit 6c1a120, "today" 2026-12-23. The prompt, the budgets, the
choice rule and the analysis script were committed before the runs.

**Result: on group F the agent (A41) states the right total for 34 of 40
questions, the fast path (E12) for 6.** Right means the total minimum, maximum
and licence points all match. The agent brings no measured gain on group C.

The frozen scorer gives E12 only 3 of 40. Two independent reviews after the
runs found that it misreads totals written as a sum ("a + b = X đến c + d =
Y") or on two lines; E12's F047, F084 and F091 are right. The tables keep the
frozen scorer; the next one shows the corrected counts:

| Group F, right of 40 | E12 | E11 | A41 | AMINI | AHYB |
|---|---|---|---|---|---|
| Frozen scorer (used by the choice rule) | 3 | 4 | 34 | 32 | 35 |
| Misread answers corrected by hand | 6 | 6 | 34 | 33 | 35 |
| Total fine only, points ignored, corrected | 9 | 10 | 34 | 33 | 35 |
| Frozen scorer, without the points sentence added by code | 3 | 4 | 23 | 31 | 35 |

Corrected, A41 minus E12 is +0.70 [0.48, 0.82]. Two things favor the agent in
this comparison. E12's prompt never asks for a total. And when the agent gives
the total fine without the licence points, code adds the points its tool
computed; 11 of A41's 34 depend on that sentence, and E12 gets none.

| Test accuracy | E12, fast path | E11 | A41, chosen | AMINI | AHYB |
|---|---|---|---|---|---|
| F, total (n=40) | 0.07 [0.00, 0.17] | 0.10 [0.03, 0.20] | 0.85 [0.72, 0.95] | 0.80 [0.68, 0.93] | 0.88 [0.75, 0.97] |
| C, cross-period (n=13) | 0.92 [0.77, 1.00] | 0.92 [0.77, 1.00] | 0.85 [0.62, 1.00] | 0.77 [0.54, 1.00] | 0.85 [0.62, 1.00] |
| A, current (n=35) | 0.97 [0.91, 1.00] | 0.94 [0.86, 1.00] | 0.94 [0.86, 1.00] | 0.97 [0.91, 1.00] | 0.94 [0.86, 1.00] |
| B, point-in-time (n=28) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Frozen scorer; intervals resample single questions. Groups D (rules) and E
(traps) have no fine to score; see the regression target below.

A41: gpt-4.1 drives the tools and writes. AMINI: gpt-4.1-mini does both. AHYB:
mini drives, gpt-4.1 writes the final answer.

### Choice of configuration

The rule (SPEC §11.4): A41 is the reference; a cheaper configuration is taken
when the one-sided 95% lower bound of its group F difference to A41 is above
−0.05.

| | F minus A41 | Lower bound | USD per question, all routes | USD per agent question | Agent p50 / p95 |
|---|---|---|---|---|---|
| A41 | reference | – | 0.0129 | 0.0254 | 20.2 s / 29.7 s |
| AMINI | −0.050 | −0.143 | 0.0061 | 0.0066 | 15.2 s / 31.9 s |
| AHYB | +0.025 | −0.077 | 0.0098 | 0.0166 | 19.3 s / 35.3 s |

Neither cheaper configuration clears the margin, so A41 is kept. This does not
show that A41 is more accurate: AHYB got one more question right, and 40
questions are too few to prove non-inferiority at 5 points. With AMINI's one
misread answer (F079) corrected its bound is −0.107, still below the margin.
The choice does depend on the points sentence: without it A41 scores lowest of
the three. USD is priced from token counts at list prices, not taken from the
Azure bill.

### Targets (SPEC §17.7), A41

| Target | Measured | |
|---|---|---|
| F above `/api/ask` | +0.775 [0.636, 0.872]; corrected +0.70 [0.48, 0.82] | ✅ |
| C not worse than E11 (CI contains 0) | −0.077 [−0.308, 0.154], n=13 | ✅ weak evidence |
| Invalid citations on agent answers: 0 | 0 of 131 | ✅ |
| No regression vs E12, groups A to E (test questions only, not all 316 of v2) | no interval wholly below 0; largest drop in fine accuracy outside C: A, −0.029 [−0.086, 0.000] | ✅ |
| Router accuracy ≥ 95% | 100% (dev 96.8%) | ✅ |
| Fallback rate ≤ 5% | 5.7% (3 of 53) | ❌ |
| Agent p95 ≤ 30 s | 29.7 s, with some rerank scores cached; 3 of 53 took longer than 30 s | ✅ not safe |

Differences are paired, with intervals from resampling clusters of questions
that share a gold provision. An invalid citation is a provision id that is not
in the corpus; whether the cited clause is the right one is citation
precision, a separate metric.

### Where the time and the errors go

| Per agent question, mean | A41 | AMINI | AHYB |
|---|---|---|---|
| Model calls / tools, seconds | 14.2 / 3.7 | 8.7 / 5.5 | 17.2 / 0.8 |
| Tool steps | 6.0 | 4.7 | 4.6 |
| Prompt tokens (cached) | 22.0k (17.5k) | 18.1k (13.5k) | 23.9k (17.2k) |
| Evidence recall (provisions only) | 0.96 | 0.97 | 0.98 |
| Tool errors, all questions | 23 | 11 | 8 |
| `finish` calls rejected by the guard, all questions | 5 | 11 | 11 |
| Fallbacks (of 53) | 3 | 3 | 6, one an LLM error |

A41 misses 6 group F questions: in 3 the gold clause was never among the
lookup's candidates, in 1 it was there and not picked, and 2 fell back to the
fast path. AMINI and AHYB fail more by picking the wrong candidate (4 and 3).
No run ended on the step, token or time budget. Evidence recall does not check
the vehicle type and date arguments that SPEC §11.6 also names.

### Limits

- Latency is in-process on one laptop with the model on Azure; for the served
  numbers see "By stage, with the agent" above. Rerank scores are cached on disk across runs:
  A41 may have hit scores from earlier runs, and AMINI and AHYB hit A41's, so
  tool times and latencies flatter all three and do not compare across
  configurations. In the A41 run the fast path took p50 6.0 s, p95 10.3 s; its
  split by stage was not recorded.
- One run per configuration on test. On dev, A41 answered 88% of the
  agent-routed questions correctly in all 3 of 3 runs (AMINI 73%, AHYB 75%).
- On dev, gpt-4.1 computed the right total but often left the licence points
  out of the text. Since 9c2a3c8, before the test runs, code adds the computed
  points when the text gives the total fine without them. Dev F for A41 went
  from 0.58 to 0.93.
- A088 (group A) is a fast-path question in every configuration; its loss
  against E12 is run-to-run variation, not the agent.
- Group F was drafted by a model and checked by one maintainer against the
  official text.

Reproduce (Azure variables as in `.env.example`; test runs once per
configuration, so use `--split dev`):

```bash
uv run --env-file .env python eval/run_agent_eval.py --config A41 --split dev --repeat 3
# also with --config E11
uv run --env-file .env python eval/run_eval.py --config E12 --onnx int8 --refuse-below 0.5 --split dev --dataset eval/data/luatgt-temporalqa-v3.jsonl
uv run python eval/agent_report.py --out out.json --e11 <dir> --e12 <dir> A41=<dir> AMINI=<dir> AHYB=<dir>
```

### The served prompt after the test (dev only)

The v3 test numbers above belong to `agent-v4` / `answer-v2`. The redesigned UI
shows the rows as a table or a list, so the agent now writes short prose
(`agent-v9`) and its check rejects joined fine ranges and change claims its rows
do not show. **The test split was not run again.** `agent-v9` was checked on
dev only: `eval/reports/A41-dev-20261225T162152Z/` (one repeat) against
`eval/reports/A41-dev-20261225T065810Z/` (`agent-v4`, three repeats).

| Dev | `agent-v9` | `agent-v4`, each repeat |
|---|---|---|
| Group F, total correct (n = 40) | 38 | 38, 36, 37 |
| Group C, fine accuracy (n = 27) | 27 | 25, 27, 26 |
| Agent fallbacks, groups C and F | 1 | 2, 4, 5 |

With one repeat these differences are within the noise of the old prompt: read
them as "not worse", not as a gain. The fast path keeps `answer-v2`: three drafts
of a friendlier `answer-v3` lowered citation precision (group A 0.75 against
0.78) or refusals (group E 17 to 20 of 21 against 21) and were dropped.

### Comparisons without a date (dev only, 2026-12-26)

Asked to compare "now and before", the agent got today's date and guessed the
periods; US-03 AC3 wants them from the earliest corpus date. Fine accuracy could
not show it, because the gold answers hold two adjacent periods. `period_gaps`
(new) lists the days no row covers. Group C, one repeat:
`eval/reports/A41-dev-20261225T185516Z/` against the `agent-v9` report above.

| Dev, group C | Fixed | Before |
|---|---|---|
| Undated questions with a period missing (n = 12) | 2 | 10 |
| Fine accuracy (n = 27) | 25 | 27 |
| Citation precision | 0.86 | 0.98 |
| Fallbacks | 1 | 1 |
| Tool steps per question | 6.1 | 6.9 |

- "Before" counts by hand from the answers; the old report has no `period_gaps`.
- The two left: C028 has no 2016 fine in the data and the answer says so; C041
  ran out of steps for 2022–2024 (same fine as the row before) and does not say.
- Fine accuracy lost C033, whose rows are right but whose prose gives an amount
  before any date, which the scorer rejects, and C036, which adds a row for the
  graver form of the act. The old prompt scored 25 to 27 in three repeats.
- Citation precision falls mostly by design: the gold does not list the 2016
  provisions these answers now cite.
- Group F replayed on the same code: all 40 answers unchanged.

## v2 test (M7)

Test split, one run per configuration (SPEC §11.4); to bound cost, only B0,
B1, E3, E5, E11 and E12 ran on v2 (the other rows are in the v1 tables
below). E12 is the served system: E9 + rerank scored against the understood
rewrite (E10) + a comparison question with no date covers the whole corpus
(E11) + only the top 10 fused candidates are reranked (E12, for CPU latency),
with answer prompt `answer-v2` (M8 A2: a past single-day question gets a
"Thời điểm áp dụng" line). Answer model `gpt-4.1`, temperature 0; E11 and E12 with ONNX int8 models and
refusal below a rerank score of 0.5, as served. Temperature 0 is not
deterministic on Azure: rerunning E11 on dev changed 77 of 211 answers, with
group scores moving up to ±0.04, so E12 vs E11 is a tie, not a gain.

| Config | Fine accuracy | Citation P | Citation R | Recall@10 | Temporal precision | Refusal P / R |
|---|---|---|---|---|---|---|
| B0 | 0.26 [0.17, 0.37] | 0.06 [0.02, 0.10] | 0.06 [0.02, 0.12] | – | – | 0.92 [0.73, 1.00] / 1.00 [1.00, 1.00] |
| B1 | 0.34 [0.24, 0.45] | 0.23 [0.16, 0.32] | 0.25 [0.17, 0.34] | 0.63 [0.53, 0.72] | 0.32 [0.29, 0.35] | 1.00 [1.00, 1.00] / 0.91 [0.71, 1.00] |
| E3 | 0.87 [0.79, 0.93] | 0.86 [0.79, 0.92] | 0.85 [0.77, 0.91] | 0.93 [0.88, 0.97] | 0.95 [0.91, 0.98] | 0.85 [0.62, 1.00] / 1.00 [1.00, 1.00] |
| E5 | 0.89 [0.82, 0.96] | 0.84 [0.78, 0.90] | 0.88 [0.82, 0.93] | 0.96 [0.92, 0.99] | 0.94 [0.90, 0.98] | 0.73 [0.50, 0.93] / 1.00 [1.00, 1.00] |
| E11 | 0.93 [0.87, 0.99] | 0.82 [0.76, 0.88] | 0.92 [0.86, 0.97] | 0.97 [0.93, 1.00] | 0.92 [0.87, 0.96] | 0.79 [0.55, 1.00] / 1.00 [1.00, 1.00] |
| E12, answer-v1 | 0.96 [0.92, 1.00] | 0.81 [0.75, 0.87] | 0.93 [0.87, 0.98] | 0.96 [0.91, 0.99] | 0.91 [0.87, 0.96] | 0.92 [0.71, 1.00] / 1.00 [1.00, 1.00] |
| E12, answer-v2 | 0.96 [0.92, 1.00] | 0.81 [0.74, 0.86] | 0.93 [0.88, 0.98] | 0.96 [0.91, 0.99] | 0.91 [0.86, 0.95] | 0.92 [0.71, 1.00] / 1.00 [1.00, 1.00] |

Fine accuracy by group (test). A C answer counts when it states each change
date (or the day before it) and each period's amounts, oldest or newest
first; earlier periods it dates are allowed (SPEC §11.2, M7):

| Config | A current | B point-in-time | C cross-period | Colloquial |
|---|---|---|---|---|
| B0 | 0.26 [0.11, 0.40] n=35 | 0.39 [0.21, 0.57] n=28 | 0.00 [0.00, 0.00] n=13 | 0.35 [0.15, 0.55] n=20 |
| B1 | 0.51 [0.34, 0.69] n=35 | 0.29 [0.14, 0.46] n=28 | 0.00 [0.00, 0.00] n=13 | 0.25 [0.10, 0.45] n=20 |
| E3 | 0.91 [0.80, 1.00] n=35 | 0.89 [0.79, 1.00] n=28 | 0.69 [0.46, 0.92] n=13 | 0.60 [0.40, 0.80] n=20 |
| E5 | 1.00 [1.00, 1.00] n=35 | 0.89 [0.79, 1.00] n=28 | 0.62 [0.38, 0.85] n=13 | 0.80 [0.60, 0.95] n=20 |
| E11 | 0.94 [0.86, 1.00] n=35 | 0.93 [0.82, 1.00] n=28 | 0.92 [0.77, 1.00] n=13 | 0.90 [0.75, 1.00] n=20 |
| E12 (v1 and v2 prompt) | 0.94 [0.86, 1.00] n=35 | 1.00 [1.00, 1.00] n=28 | 0.92 [0.77, 1.00] n=13 | 0.95 [0.85, 1.00] n=20 |

Paired differences on test (all groups; `eval/compare.py`):

| Run | Fine acc. | Citation P | MRR | Temporal precision |
|---|---|---|---|---|
| B0 vs B1 | −0.08 [−0.20, +0.05] | −0.16 [−0.26, −0.07] | – | – |
| E3 vs B1 | +0.53 [+0.42, +0.64] | +0.62 [+0.52, +0.72] | +0.48 [+0.40, +0.57] | +0.62 [+0.58, +0.67] |
| E5 vs B1 | +0.55 [+0.43, +0.67] | +0.62 [+0.51, +0.71] | +0.53 [+0.45, +0.62] | +0.62 [+0.57, +0.67] |
| E11 vs B1 | +0.59 [+0.49, +0.70] | +0.58 [+0.47, +0.68] | +0.54 [+0.45, +0.64] | +0.60 [+0.55, +0.65] |
| E11 vs E5 | +0.04 [−0.03, +0.12] | −0.03 [−0.09, +0.02] | +0.01 [−0.06, +0.07] | −0.02 [−0.05, +0.01] |
| E12 (answer-v1) vs E11 | +0.03 [+0.00, +0.07] | −0.01 [−0.05, +0.02] | +0.01 [−0.01, +0.04] | −0.00 [−0.02, +0.01] |
| E12 answer-v2 vs answer-v1 | 0.00 [0.00, 0.00] | −0.00 [−0.03, +0.02] | +0.01 [−0.01, +0.03] | −0.00 [−0.01, +0.00] |

- The headline holds on new questions: on point-in-time questions (B,
  n = 28) the period filter takes fine accuracy from 0.29 (B1) to 0.89 (E3),
  paired +0.61 [+0.43, +0.79]; B1's temporal precision on B is 0.24.
- E11 also answers comparisons that name no date ("hiện nay và trước
  đây"): C 0.92 vs E5 0.62, paired +0.31
  [+0.08, +0.54] (n = 13). On dev, E11 vs E10 alone: C +0.41 [+0.22, +0.59].
- Colloquial questions: E3 0.60, E5 0.80, E11 0.90 (E11 vs E5 +0.10
  [0.00, +0.25], n = 20).
- Overall E11 vs E5 is inconclusive (+0.04 [−0.03, +0.12]), and so is
  citation precision (−0.03). E11 gets 5 fine questions wrong: A047 (the
  vehicle filter drops a "xe bánh xích" clause filed under cars, as in v1),
  C023, and A088, B048, B078 where the model answers "not found" with the
  gold clause in context (refusal precision 0.79).
- Prompt `answer-v2` (M8 A2): group B questions with a past date were
  refused ("not found") although the gold clause was in context, since every
  passage's validity ends before today. answer-v2 adds the applied date to
  the user message when the question names one past day; it changes 57 dev
  prompts, all group B. On those 57, fine accuracy 0.947 → 1.000, +0.05
  [0.00, 0.12] (`E12-dev-20261208T074159Z` vs `E11-dev-20261208T062025Z`;
  fixes B045, B051, B082, breaks none). On test it changes nothing
  (`E12-test-20261208T081112Z` vs `E12-test-20261208T064825Z`, every paired
  difference holds 0; fine accuracy 0.96 both): B048 and B078 were already
  answered in the answer-v1 E12 run, and A088 still answers "not found" (a
  different pattern, not a past date).
- An E12 answer-v2 run on the v1 test split (`E12-test-20261208T080421Z`,
  `--dataset` left out by mistake) is kept as a record and not reported.
- More-favorable-law note (§4.4, US-02 AC3; M8 A9) is a deterministic rule
  (`src/luatgt/generation/favorable.py`): only for a cited behavior whose
  record valid today, same vehicle and most similar behavior text (Jaccard
  ≥ 0.45), is strictly lighter (lower maximum fine, minimum fine and
  suspension not higher). It fires 0 times on dev and test: Decree 168/2024
  raised or kept every benchmarked fine.
- The rerank change (E10) was picked on dev and 10 live probes (8/10 →
  10/10, e.g. the motorbike red-light question); E10 has no test run.
- The run records say `dirty`: the only uncommitted files at launch were
  dev run folders under `eval/reports/`; the code is commit 9496940.

### Faithfulness (M8 A3)

Faithful rate: share of judged answers with no unsupported or contradicted
claim, by an in-house Vietnamese claim-level judge (`eval/judge.py --metric
vn`, prompt `vn-claims-v1`, `gpt-4.1-mini` deployment `draft-mini`, not the
answer model `gpt-4.1`; SPEC §11.5 fallback). Against 30 human grades it
agrees 0.800, kappa 0.552 (bar 0.80, met with no margin; in-sample, one
grader); DeepEval's built-in metric failed (0.733, kappa 0.216). Refusals are
n/a; rows whose context cannot be rebuilt are skipped. `as_of` stated is a
regex check per answer, not a judge call.

| Config | Faithful rate | n judged | Skipped | `as_of` stated |
|---|---|---|---|---|
| B1 | 0.24 [0.14, 0.34] | 71 | 24 | 0.35 [0.25, 0.45] n=95 |
| E3 | 0.84 [0.77, 0.92] | 90 | 2 | 0.17 [0.10, 0.26] n=92 |
| E11 | 0.77 [0.68, 0.86] | 87 | 4 | 0.24 [0.16, 0.34] n=91 |
| E12, answer-v2 | 0.82 [0.74, 0.90] | 89 | 4 | 0.30 [0.22, 0.40] n=93 |

By group (E: every answer a refusal, except one judged B1 answer, unfaithful):

| Config | A current | B point-in-time | C cross-period | D rules |
|---|---|---|---|---|
| B1 | 0.19 [0.08, 0.35] n=26 | 0.00 [0.00, 0.00] n=20 | 0.29 [0.00, 0.57] n=7 | 0.59 [0.35, 0.82] n=17 |
| E3 | 0.89 [0.77, 0.97] n=35 | 0.78 [0.63, 0.93] n=27 | 0.60 [0.30, 0.90] n=10 | 1.00 [1.00, 1.00] n=18 |
| E11 | 0.88 [0.76, 0.97] n=34 | 0.46 [0.27, 0.65] n=26 | 0.89 [0.67, 1.00] n=9 | 0.94 [0.83, 1.00] n=18 |
| E12, answer-v2 | 0.91 [0.82, 1.00] n=34 | 0.64 [0.46, 0.82] n=28 | 0.78 [0.56, 1.00] n=9 | 0.94 [0.83, 1.00] n=18 |

- B1 skips 24 of 105 rows: its long provisions are split into chunks with the
  same ids, so the judged context cannot be rebuilt. Its 0.24 covers an
  easier subset.
- The judge marks a date that appears only in the question as unsupported
  (2 of 6 calibration disagreements). Most group B failures are only that:
  unfaithful answers whose failed claims are all dates, E3 5 of 6, E11 11
  of 14, E12 8 of 10 (measured on the judge rows). Without them group B is
  E3 0.96, E11 0.88, E12 0.93. So group B mostly measures how often an
  answer restates the asked date (`as_of` stated: E3 0.17, E11 0.24), not
  invented law; E11 B 0.46 vs E12 B 0.64 is not an answer-quality gap.
- E3, E11 and E12 differ inside overlapping CIs: inconclusive.
- Cost: calibration $0.10 (DeepEval) + $0.06 (vn judge); full scoring ≈ $0.60.

Runs: `eval/reports/*-test-20261208T*/`; dev runs next to them.

## v1 test (M4–M6)

Benchmark `LuatGT-TemporalQA` v1 (`eval/data/luatgt-temporalqa-v1.jsonl`):
179 human-reviewed questions (A current fines 60, B point-in-time 47,
C cross-period 24, D rules 30, E traps 18; 36 colloquial), split dev 117 /
test 62 by provision family. Pinned "today": 2026-12-02.

Test split, one run per configuration (SPEC §11.4). Cells: point estimate
[95% bootstrap CI, 1,000 resamples]; n per cell in the run's `report.md`.
Answer model: Azure OpenAI `gpt-4.1` (deployment `answer-main`), temperature 0.

| Config | Fine accuracy | Citation P | Citation R | Recall@10 | Temporal precision | Refusal P / R |
|---|---|---|---|---|---|---|
| B0 closed-book | 0.20 [0.09, 0.30] | 0.02 [0.00, 0.05] | 0.02 [0.00, 0.05] | – | – | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |
| B1 naive RAG | 0.37 [0.24, 0.52] | 0.22 [0.12, 0.32] | 0.25 [0.14, 0.36] | 0.65 [0.53, 0.77] | 0.45 [0.40, 0.51] | 0.83 [0.50, 1.00] / 0.83 [0.43, 1.00] |
| E1 point chunks | 0.85 [0.74, 0.93] | 0.89 [0.81, 0.96] | 0.87 [0.78, 0.95] | 0.96 [0.90, 1.00] | 0.40 [0.35, 0.45] | 0.67 [0.33, 1.00] / 1.00 [1.00, 1.00] |
| E2 + BM25/RRF | 0.83 [0.72, 0.93] | 0.80 [0.69, 0.89] | 0.83 [0.73, 0.92] | 0.91 [0.83, 0.98] | 0.44 [0.39, 0.49] | 1.00 [1.00, 1.00] / 1.00 [1.00, 1.00] |
| E3 + period filter | 0.91 [0.83, 0.98] | 0.88 [0.79, 0.95] | 0.90 [0.81, 0.97] | 0.95 [0.88, 0.99] | 0.91 [0.86, 0.96] | 0.86 [0.54, 1.00] / 1.00 [1.00, 1.00] |
| E4 + reference expansion | 0.89 [0.80, 0.98] | 0.83 [0.73, 0.91] | 0.87 [0.78, 0.95] | 0.95 [0.88, 0.99] | 0.91 [0.86, 0.96] | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |
| E5 + reranker | 0.93 [0.85, 1.00] | 0.90 [0.83, 0.96] | 0.94 [0.88, 0.99] | 1.00 [1.00, 1.00] | 0.90 [0.84, 0.96] | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |
| E6 + violation records | 0.93 [0.85, 1.00] | 0.81 [0.72, 0.89] | 0.90 [0.82, 0.96] | 1.00 [1.00, 1.00] | 0.90 [0.84, 0.96] | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |
| E7 + verification, refusal | 0.93 [0.85, 1.00] | 0.80 [0.72, 0.88] | 0.92 [0.85, 0.97] | 1.00 [1.00, 1.00] | 0.90 [0.83, 0.96] | 1.00 [1.00, 1.00] / 1.00 [1.00, 1.00] |
| E9 + rewrite retrieval, vehicle filter, ONNX int8 (served) | 0.91 [0.83, 0.98] | 0.80 [0.72, 0.88] | 0.90 [0.81, 0.96] | 0.96 [0.91, 1.00] | 0.91 [0.85, 0.96] | 0.86 [0.50, 1.00] / 1.00 [1.00, 1.00] |

E1–E7 are cumulative (SPEC §11.3): each adds one step to the one before.
All retrieve 30 candidates and give the answer model the top 5, with the
same prompt and model as B1. E6 adds the structured violation records of
the context provisions (fine range, licence suspension, points) as a block
in the prompt; E7 adds a query-understanding call, citation and number
verification with one regeneration, and refusal (out-of-scope intent, top
rerank score below 0.5, `as_of` outside the corpus). E8 also retrieves with
the understood rewrite of the question and fuses both candidate lists (dev
only: citation precision +0.02 [+0.01, +0.04] vs E7, no other change; dev
has no colloquial wording for the rewrite to gain on). E9, the
configuration the API serves, adds a vehicle-type filter on candidates and
runs the embedder and reranker as ONNX int8 (`models/export_onnx.py`).

Fine accuracy by group (test). A C answer counts only when it states each
change date and each period's amounts in order:

| Config | A current | B point-in-time | C cross-period | Colloquial |
|---|---|---|---|---|
| B0 | 0.25 [0.10, 0.45] n=20 | 0.24 [0.06, 0.47] n=17 | 0.00 [0.00, 0.00] n=9 | 0.10 [0.00, 0.30] n=10 |
| B1 | 0.60 [0.35, 0.80] n=20 | 0.29 [0.12, 0.53] n=17 | 0.00 [0.00, 0.00] n=9 | 0.30 [0.00, 0.60] n=10 |
| E1 | 0.80 [0.60, 0.95] n=20 | 1.00 [1.00, 1.00] n=17 | 0.67 [0.33, 0.89] n=9 | 0.70 [0.40, 1.00] n=10 |
| E2 | 0.90 [0.75, 1.00] n=20 | 0.76 [0.53, 0.94] n=17 | 0.78 [0.44, 1.00] n=9 | 0.40 [0.10, 0.70] n=10 |
| E3 | 0.95 [0.85, 1.00] n=20 | 0.94 [0.82, 1.00] n=17 | 0.78 [0.44, 1.00] n=9 | 0.60 [0.30, 0.90] n=10 |
| E4 | 0.95 [0.85, 1.00] n=20 | 0.88 [0.71, 1.00] n=17 | 0.78 [0.44, 1.00] n=9 | 0.60 [0.30, 0.90] n=10 |
| E5 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=17 | 0.67 [0.33, 0.89] n=9 | 0.80 [0.50, 1.00] n=10 |
| E6 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=17 | 0.67 [0.33, 0.89] n=9 | 0.80 [0.50, 1.00] n=10 |
| E7 | 1.00 [1.00, 1.00] n=20 | 1.00 [1.00, 1.00] n=17 | 0.67 [0.33, 0.89] n=9 | 0.80 [0.50, 1.00] n=10 |
| E9 | 0.90 [0.75, 1.00] n=20 | 0.94 [0.82, 1.00] n=17 | 0.89 [0.67, 1.00] n=9 | 0.90 [0.70, 1.00] n=10 |

Paired differences on test (all groups; 95% CI from resampling the same
questions for both runs, `eval/compare.py`). "vs previous" is each step's
own effect:

| Config | Fine acc. vs B1 | Citation P vs B1 | Fine acc. vs previous | Citation P vs previous | MRR vs previous | Temporal precision vs previous |
|---|---|---|---|---|---|---|
| E1 | +0.48 [+0.33, +0.63] | +0.66 [+0.54, +0.79] | – | – | – | – |
| E2 | +0.46 [+0.30, +0.61] | +0.57 [+0.42, +0.71] | −0.02 [−0.13, +0.09] | −0.10 [−0.19, −0.02] | −0.00 [−0.08, +0.07] | +0.04 [−0.00, +0.08] |
| E3 | +0.54 [+0.41, +0.70] | +0.66 [+0.52, +0.78] | +0.09 [+0.02, +0.17] | +0.08 [+0.03, +0.15] | +0.20 [+0.13, +0.28] | +0.48 [+0.41, +0.54] |
| E4 | +0.52 [+0.37, +0.67] | +0.62 [+0.47, +0.74] | −0.02 [−0.07, +0.00] | −0.05 [−0.11, −0.01] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| E5 | +0.57 [+0.41, +0.72] | +0.67 [+0.54, +0.79] | +0.04 [−0.04, +0.13] | +0.08 [+0.00, +0.17] | +0.05 [+0.00, +0.11] | −0.01 [−0.02, +0.00] |
| E6 | +0.57 [+0.41, +0.72] | +0.59 [+0.45, +0.71] | +0.00 [+0.00, +0.00] | −0.09 [−0.16, −0.01] | +0.01 [+0.00, +0.03] | −0.00 [−0.01, +0.00] |
| E7 | +0.57 [+0.41, +0.72] | +0.58 [+0.45, +0.70] | +0.00 [+0.00, +0.00] | −0.01 [−0.04, +0.03] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| E9 (vs E7) | +0.54 [+0.39, +0.72] | +0.58 [+0.44, +0.71] | −0.02 [−0.11, +0.07] | +0.00 [−0.06, +0.06] | +0.01 [−0.06, +0.07] | +0.01 [−0.01, +0.02] |

Runs: `eval/reports/B0-test-20261202T172233Z/`,
`eval/reports/B1-test-20261202T172533Z/`, `eval/reports/E1-test-…/` to
`E7-test-…/` (config, commit, dataset and corpus hashes, token usage,
per-sample answers; paired comparisons in `paired-vs-*.md`). Dev runs are
stored next to them.

The E test runs predate four branch-review fixes (commits dd43c91–6295a32):
the index no longer holds amending Articles already consolidated into the
documents they amend, whose text carried the amending document's date
(e.g. a 2029 camera rule dated 2026-08-15) past the period filter; a year
after a numbered decree counts as a date; an expansion must overlap the
hit's version; `compare.py` refuses runs with different reference dates.
The test split runs once per milestone, so only dev was rerun
(`eval/reports/E?-dev-20261203T17*`): against the earlier dev runs every
metric moves by at most 0.05 (fine accuracy E1–E5 0.87, 0.91, 0.95, 0.94,
0.95), and every step keeps its direction except E2, whose citation
precision on dev is now flat (+0.00) instead of lower.
Answer metrics were rescored from the stored answers with `eval/rescore.py`
(no new model calls); each `run.json` records the scorer commit under
`rescored`.

What the numbers say, and what they do not:

- Retrieval helps current-law questions (A: 0.25 → 0.60) but barely moves
  point-in-time ones (B: 0.24 → 0.29): B1 retrieves chunks from the wrong
  period (temporal precision 0.25 on B). This is the direction SPEC §11.3
  predicts; with n = 17 the intervals overlap, so it is not yet shown.
- B1 cuts the law into fixed 512-token chunks, so a point is often separated
  from its clause's "Phạt tiền từ …" line and the model guesses the amount.
- Neither baseline gets a cross-period question right (C: 0/9 each). The
  three test answers with the right amounts all name the wrong change date
  (01/01/2024 or 01/07/2024; it is 01/01/2025).
- E1 is the largest step (fine accuracy +0.48 over B1). It changes two
  things at once: the corpus (consolidated versions instead of enacted
  text) and the chunking (one point per chunk, with a document > Article >
  Clause header, the clause's lead line and its validity dates). Per
  question, dev + test: of the 70 questions E1 gets right and B1 gets
  wrong, 46 are ones where B1 had no gold provision in its top 5
  (retrieval). In the other 24, B1 did retrieve the gold provision but
  answered wrong; in 19 of them that passage did not hold the gold
  provision's Article, so "Điều N" and its heading were missing. Given a
  gold provision in the top 5, B1 answers right 29/54 times and E1 110/119.
  The two causes are not measured apart (no E1 run without the header).
  The gain is not a scoring artifact: every E1 passage that matched a gold
  id in groups A–C held exactly one provision, while B1's held 12.7 on
  average, so B1's recall is the one credited generously.
- The period filter (E3) is the only step that clearly helps answers:
  +0.09 fine accuracy, MRR +0.20, temporal precision 0.44 → 0.91.
- BM25 (E2) does not help, and it hurts colloquial questions (0.70 → 0.40
  on test): their words rarely match the legal text.
- Reference expansion (E4) lowers citation precision (−0.05): the model
  also cites the added penalty clauses that gold does not list. Fine
  accuracy does not change.
- The reranker (E5) adds +0.08 citation precision and +0.05 MRR, with
  intervals touching 0; fine accuracy +0.04 is not shown. It runs on CPU:
  about 1 hour for the 62 test questions.
- The violation records (E6) do not move fine accuracy (0.93, the same 43
  of 46 questions as E5) and lower citation precision −0.09 [−0.16, −0.01]:
  with the suspension and points in front of it, the model also cites the
  additional-penalty Points, which gold does not list (the E4 effect again).
  They are what the API returns as `structured` (US-01 AC4).
- Invalid citations (no such provision, or not in force on the question's
  date; group C: existence only; `eval/citation_validity.py`): B1 51 of 142
  = 35.9% (95% CI 26.4–45.8%; 35 no such provision, 16 not in force) on v2
  test; E3 0 of 107, E11 0 of 143 (rule-of-three upper bound 2.1%). On v1
  test E1, which has no date filter, is already 0 of 63 (E2 1 of 73), so
  provision-level chunks remove them, not the date filter or E7. Citations
  the parser cannot read are left out (B1 v2: 4 such mentions).
- Verification and refusal (E7) change no answer metric on test (every
  difference vs E6 within ±0.02). All 6 group E traps are refused (refusal
  P/R 1.00/1.00, E5 0.86/1.00): 2 by intent, 1 by the score threshold, 3 by
  the model; 1 regeneration, no low-confidence answer. Latency p50 3.1 s,
  p95 4.5 s per question, with the reranker scores cached from M4; live
  reranking on CPU adds tens of seconds.
- The violation records are rule-based; a 30-record spot check measured
  83.3% precision (25/30, 95% CI 66.4–92.7%; 14 graded by hand, 16 by a
  model pre-check). The four extractor errors it found (conditional
  sentences, a parenthesized condition, vehicle-limited points, a record
  spanning an amended source) were fixed after the E6/E7 test runs, which
  used the earlier records. Rerun on dev only: E7 fine accuracy +0.01
  [0.00, +0.04], citation precision −0.01 [−0.03, 0.00]
  (`eval/reports/E7-dev-20261204T020357Z/`).
- E9 vs E7 on test is inconclusive overall (fine accuracy −0.02
  [−0.11, +0.07]; every interval holds 0). Seven questions change: C008,
  C015 (cross-period, now both periods) and D009 gain; A047 and B022 lose
  because query understanding calls a "xe bánh xích" (tracked vehicle) a
  tractor while its Article is filed under cars, so the vehicle filter drops
  the gold clause (a known limit of the filter, fixed with M7's measurement);
  A045 and B048 lose at generation (gold retrieved, the model cites another
  clause or answers "not found"). The colloquial slice gains MRR +0.19
  [0.00, +0.38] (n = 13). Run: `eval/reports/E9-test-20261204T183355Z/`.
- ONNX int8 vs torch (dev, 117 questions): fine accuracy −0.01 [−0.04,
  0.00], one answer flips; peak RAM 2.1 GB vs 5.3 GB, which fits the 4 GiB
  container (SPEC §8.1).
- C (cross-period) stays the hardest group at 0.67–0.78 for E1–E7 (E9:
  0.89 [0.67, 1.00]) with n = 9, and
  temporal precision on C is lower than B1's for every E config (E5 −0.14):
  an E chunk counts only when its interval holds `as_of`, while a C
  question needs every period's version.
- Limits of v1: C gold spans two adjacent periods only; D has no
  point-deduction or rule-plus-penalty questions yet; provisions touched by
  238/2026 and 118/2025 are left out of gold; the corpus behind gold was
  measured at 98.0% precision (spot check, 95% CI 89.5–99.6%), so a few gold
  answers may be wrong. An article cited without a full document number
  ("Điều 7 Nghị định 168") counts as a wrong citation; one the parser
  cannot split out of a list is not counted. A C answer that adds an extra period
  with repeated amounts is not penalized. The M7 group C scorer changes no
  stored v1 score.

Reproduce (needs Azure OpenAI variables, see `.env.example`). The corpus is
not in git: download each file listed in `data/sources.yaml` by hand into
`data/raw/`, then check and consolidate it into `data/processed/consolidated/`:

```bash
uv sync --group embed
uv run python -m luatgt.ingest.fetch        # every listed file exists, hash matches
uv run python -m luatgt.ingest.consolidate  # writes data/processed/consolidated/
uv run --group ingest python -m luatgt.ingest.extract  # violation records for E6/E7
uv run python eval/validate_dataset.py --current 2026-12-02 eval/data/luatgt-temporalqa-v1.jsonl
uv run --env-file .env python eval/run_eval.py --config B0 --split dev
uv run --env-file .env python eval/run_eval.py --config B1 --split dev
uv run --group embed --env-file .env python eval/run_eval.py --config E5 --split dev  # E1..E5
uv run --group embed --env-file .env python eval/run_eval.py --config E7 --refuse-below 0.5 --split dev  # E6 without --refuse-below
uv run --group embed --group ingest python models/export_onnx.py  # once: ONNX exports for --onnx
uv run --env-file .env python eval/run_eval.py --config E9 --onnx int8 --refuse-below 0.5 --split dev
uv run --env-file .env python eval/run_eval.py --config E12 --onnx int8 --refuse-below 0.5 --split dev --dataset eval/data/luatgt-temporalqa-v2.jsonl
uv run python eval/compare.py eval/reports/<E run> eval/reports/<B1 run>
```
