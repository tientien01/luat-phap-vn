# Execution Plan: M10 smaller reranker

Date: 2026-12-28

## Status

Completed 2027-01-02, PR #44 (`bc28b8b`), deployed.

## Outcome

The API serves a reranker that takes at most half the time of today's
`bge-reranker-v2-m3` int8, with answers that are not measurably worse (rule
below). The result, positive or negative, is in `docs/results.md`. If we train
a model, it is on HuggingFace with a card.

## Context

- Scope and "done when": `docs/roadmap.md` §13, row M10. This plan changes no
  SPEC rule; that row is the milestone's spec, so there is no separate folder.
- Choice rule: `docs/product/evaluation.md` §11.4 (non-inferiority, −5 points).
- Gate: met narrowly, `docs/results.md` "By stage, with the agent".
- Code: `src/luatgt/retrieval/rerank.py`, `models/export_onnx.py`,
  `eval/bench_models.py`, `eval/run_eval.py`, `src/luatgt/api/main.py`,
  `src/luatgt/agent/backends.py`, `src/luatgt/agent/guard.py`.
- Size large, risk high (reported numbers): acceptance tests before code, and
  an independent review before the PR.

### What we know

| Fact | Value | Source |
|---|---|---|
| Rerank time, production | mean 2.19 s, 33% of an answer | measured, 2026-12-27, n = 17 |
| Fast path p95 | 8.0 s, target 8 s; 5.4 s with no rerank at all | measured / computed from it |
| Query + passage length | p50 188 tokens, p90 419; 25% over 256, 6% over 512 | measured, 162 dev questions |
| Corpus | 5,271 chunks, 2,303 violation records | measured |
| Effect of the reranker on v1 test (E5 vs E4) | fine accuracy 0.93 vs 0.89, overlapping CIs | `docs/results.md` |

Speed probe, 2026-12-28: laptop, 2 threads, the same 3 dev questions with 10
passages each. Absolute times are slower than on Azure, so only the ratio is used.

| Model | Mean | Ratio to bge |
|---|---|---|
| bge-reranker-v2-m3 int8 (served) | 6.15 s | 1.00 |
| mMiniLM int8, max 512 tokens | 1.33 s | 0.22 |
| Horizon multilingual-reranker-small, only embeddings in int8 | 3.24 s | 0.53 |

If the ratio holds on Azure, mMiniLM reranks in about 0.5 s (inferred). Its
ranking quality on our questions is not measured yet.

## Scope

In scope:

- Compare ready-made rerankers, then distill a small one.
- One reranker for both the fast path and the agent.
- Score thresholds and candidate pool size for the new model, tuned on dev.
- Serve the winner; publish model and card after the user's OK.

Out of scope:

- The two LLM calls (59% of the time), the embedder, retrieval.
- GPU serving, a hosted rerank API, the Serving Lab.
- New benchmark questions.

## Approach

### Step 1. Offline ranking benchmark (no LLM cost)

Save, for each dev question with gold provisions, the 30 fused candidates and
the text the reranker sees (from cached query understanding). A script scores
them with any reranker and reports, with paired bootstrap CIs against bge:

- **Recall@5**, the main metric: the answer model reads the top 5.
- MRR and Hit@1, per group and for colloquial questions.
- For the agent: Recall@5 and Hit@1 on violation records, groups C and F.
- For refusals: how well the top score separates group E from the rest.

It must reproduce bge's Recall@5 and MRR from the E12 dev run on the served
pool of 10. If it does not, fix the script before comparing anything.

### Step 2. Ready-made models

| Candidate | Size | Why, and what to watch |
|---|---|---|
| bge-reranker-v2-m3 | 568M | Reference and teacher |
| No reranker | 0 | Floor: shows what the reranker is worth |
| mMiniLMv2-L12 (mMARCO) | 118M | Same tokenizer as bge, fastest in the probe |
| Horizon multilingual-reranker-small | 141M | November 2026, distilled from Qwen3-Reranker-4B; trained at 384 tokens |
| Lupe multilingual-reranker-small | 141M | November 2026; claims to beat the two above on MIRACL |
| PhoRanker | 135M | Vietnamese only; 256-token limit cuts 25% of our pairs; word segmentation time counts |

Excluded: jina-reranker-v2 (non-commercial licence); ViRanker and
AITeamVN/Vietnamese_Reranker (568M, as slow as bge); gte-multilingual-reranker-base
(306M, unlikely to halve the time; added back only if every small model fails).

Each is exported to int8 the same way and timed interleaved on 2 threads. A
faster model may rerank 20 or 30 candidates instead of 10 in the same budget;
pools 10, 20 and 30 are all reported.

**Stop and report to the user**, with the table, before any training.

#### Result, 2026-12-28 (dev, measured)

Full tables: `eval/reports/M10-rerank-dev-20261228/`. "Fast" is the 155 questions
with gold that production answers on the fast path; "agent" is 228 violation
lookups of the 75 questions routed to the agent. Brackets: 95% cluster CI.

| Model (int8) | Time vs bge | Fast Recall@5 | Fast Hit@1 | Fast Hit@1 minus bge | Agent Hit@1 |
|---|---|---|---|---|---|
| bge (served) | 1.00 | 0.987 | 0.923 | | 0.790 |
| **lupe** | 0.31 | 0.987 | 0.871 | −0.052 [−0.103, −0.006] | 0.737 |
| horizon | 0.31 | 0.987 | 0.819 | −0.103 [−0.161, −0.045] | 0.797 |
| mMiniLM | 0.15 | 0.974 | 0.832 | −0.090 [−0.142, −0.039] | 0.793 |
| PhoRanker | 0.21 | 0.955 | 0.755 | −0.168 [−0.232, −0.103] | 0.647 |
| no reranker | 0 | 0.968 | 0.800 | −0.123 [−0.187, −0.058] | 0.717 |

- Step 1 holds: bge gives the stored E12 dev run's Recall@5 (0.952) and MRR
  (0.939) on its 230 questions. 239 of 251 rankings are identical, none has the
  same pool in another order, and 12 have a slightly different pool (the corpus
  changed since that run; cause inferred).
- Lupe is the best small model on the fast path: bge's Recall@5 at a third of the
  time. It puts the right clause first less often, and separates group E less well
  (AUC 0.86 vs 0.92, only 12 questions).
- A pool of 20 adds one question's worth of Recall@5 at most (0.994); 30 adds
  nothing more.
- Agent Recall@5 is 0.973 even with no reranker, so only Hit@1 tells models apart
  there. No agent replay called `search_provisions`.
- Two settings mattered. Cutting input at 512 tokens cost lupe and horizon 0.02 to
  0.03 of Recall@5, so both read 1,024. Per-tensor int8 cost lupe 0.05 of Hit@1, so
  the candidates are quantized per channel. Both were picked on this same dev set.
- Limits: this measures ranking, not answers; time is a ratio from 8 questions on a
  laptop with 2 threads, not Azure.

### Step 3. Training data

- An LLM (`gpt-4.1-mini`) writes about 3 questions per provision, formal and
  colloquial, naming the vehicle. Target 5,000 to 8,000 questions. Estimated
  cost under $3; a 50-provision pilot gives the real figure first.
- Each question gets its source passage plus about 8 hard negatives: the same
  behavior for another vehicle, a neighboring point, and top wrong hits from
  our own retrieval at the same date.
- bge scores every pair. Drop questions where bge ranks the source passage
  badly, and negatives that score as high as it (likely also correct).
- **Leakage guard:** provision families that hold a dev or test gold answer are
  never the source of a training question, and questions close to a benchmark
  question are removed. A test enforces both.
- The user reads 50 random samples before training.

#### Pilot, 2026-12-28 (measured)

`eval/rerank_data.py`, 50 provisions, `data/processed/rerank/pilot/` (not in Git).

- 131 usable questions of 140 asked: 4 replies unusable, 4 dropped because bge ranks
  the source below 3rd, 1 with too few negatives. 7.5 negatives each on average.
- Cost 0.019 USD, so about 0.0004 per provision; all usable ones cost under 1 USD.
- Three styles, as the reranker gets three kinds of query: the rewritten legal
  question, a colloquial one, and the agent's short phrase, which is scored against
  record texts and not chunks.
- **The guard as planned leaves almost nothing on driving.** Excluding whole
  clauses of dev and test gold, plus the same act in other decrees, leaves 67
  distinct car and 5 motorbike acts of 484 and 171. The pilot used: whole clauses
  for test, exact provisions for dev. That leaves about 1,600 passages: 164 car,
  79 motorbike, 24 bicycle, 169 tractor, 854 with no vehicle, 305 law rules.
- At 2.6 questions each that is about 4,200, under the 5,000 target; two wordings
  per style would reach it.
- To fix before the full run: legal questions copy the clause and run longer than
  production's rewrites; colloquial ones nearly all start with "đi xe"; one changed
  the act ("không mang theo" registration became "không có"), and bge did not drop it.
- Teacher scores must be stored as logits: after the sigmoid, source and hard
  negative both read 0.99 to 1.00, which leaves MarginMSE no gap to learn.

#### Review of the pilot and second pilot, 2026-12-28 (measured)

The user and another AI reviewed the 50 samples; two subagents then judged the
samples again, notes in hand, and the script.

- First pilot: 8 of 50 samples with a wrong meaning or label, 6 more clumsy.
- **Leak found and closed:** a record's text names no vehicle, so 39 allowed records
  read the same as a test answer for another vehicle, and 8 such passages were in the
  pilot. The guard now blocks near-copies (overlap 0.9) under any vehicle, and
  rewordings from 0.6, not 0.71, for the same vehicle.
- Also changed: one act per question, a 40-word cap, varied openings, no dates on law
  rules, dates on some current rules, logits kept, input hashes in `run.json`.
- A second LLM call checks each question against its passages. On the labelled
  samples it caught 2 of 10 bad ones and dropped 3 of 65 good ones: a weak net.
- Second pilot (new provisions, same reviewer): 9 of 50 still faulty, but no question
  about the wrong act; 8 are passages marked wrong that also answer (the same act
  fined for owners, passengers or another vehicle). MarginMSE learns bge's score gap
  and not the label, so this blocks nothing. **Never train on these labels as hard
  ones, and do not pick a checkpoint by label accuracy on held-out rows.**
- 0.065 USD for 50 provisions; the full set is estimated under 2.5 USD.

#### Full set, 2026-12-28 (measured)

`data/processed/rerank/train-v2/rows.jsonl` (32 MB, not in Git; hashes and counts
in `eval/reports/M10-train-data-20261228/run.json`).

- 4,351 questions from 1,081 provisions, 8.7 passages each, 37,964 pairs. Under the
  5,000 target: the guard leaves only 230 provisions on driving a car, motorbike,
  bicycle or on foot. 1.47 USD.
- By vehicle: car 1,075, motorbike 514, tractor 720, bicycle 148, pedestrian 16,
  none 1,878. Held out by Clause for picking an epoch: 424.
- Audit by a script that does not use the guard: 0 passages in a test clause, 0 that
  touch a dev gold provision, 0 that hold a gold record's wording, 0 benchmark
  questions. The first build failed it (18 passages held a test answer inside a
  longer text), hence `drop_copies`.

- Found in review, 2027-01-02: the negatives that bge scores as high as the source were
  not removed, only whole questions whose source ranks badly (32). MarginMSE learns
  the gap and not the label, so harmless as far as reasoned, not measured.

### Step 4. Distillation

- Student: the best small model from step 2, already a reranker, so it starts
  from a working state.
- Loss: MarginMSE. The student learns the *gap* bge puts between a right and a
  wrong passage, not bge's exact scores.
- `CrossEncoderTrainer` from sentence-transformers on a free Kaggle or Colab
  T4. The user starts the notebook; no NVIDIA GPU was found on the laptop.
- 3 seeds, checkpoint picked on a held-out slice of the generated data, then
  compared on dev. At most 3 training rounds, one change each.

#### Result, 2027-01-02 (dev, measured)

Full tables: `eval/reports/M10-distill-dev-20270102/`. Pool 10 on the fast path
(155 questions with gold), 20 on the agent (75 questions). Brackets: 95% cluster CI.

| Model (int8) | Time vs bge | Fast Hit@1 | minus bge | minus lupe | Agent Hit@1 |
|---|---|---|---|---|---|
| bge (served) | 1.00 | 0.923 | | | 0.790 |
| lupe (start) | 0.31 | 0.871 | −0.052 [−0.103, −0.006] | | 0.737 |
| seed 0 | 0.31 | 0.903 | −0.019 [−0.065, +0.026] | +0.032 [−0.013, +0.084] | 0.783 |
| seed 1 | 0.31 | 0.897 | −0.026 [−0.071, +0.019] | +0.026 [−0.019, +0.071] | 0.789 |
| **seed 2** | 0.30 | 0.916 | −0.006 [−0.045, +0.032] | +0.045 [+0.006, +0.090] | 0.793 |

- Recall@5 is 0.987 for bge, lupe and every seed, so the gain is in the order of the
  top passages, not in what the answer model gets to read.
- All three seeds beat lupe on both paths; the mean over seeds is 0.905, which is the
  fairer figure for the method. Seed 2 was picked on this same dev set.
- Group D (35 questions) did not gain: 0.829 for every seed, 0.857 lupe, 0.886 bge.
- Refusal separation is back at bge's level (AUC 0.92, lupe 0.86; 12 E questions).
- No difference from bge is proven either way at this size.
- Thresholds for seed 2: 0.6 and 0.6. On dev that refuses no answerable fast-path
  question and 2 of the 12 E questions that reach the reranker; the others are left
  to the answer model, as with bge.

### Step 5. Full system on dev

At most two finalists (best ready-made, best trained) run the full pipeline:

- Two thresholds belong to bge's score scale and are set again per model:
  `REFUSE_BELOW` (0.5, `api/main.py`) and the agent's `UNLIKE_BELOW`
  (`agent/guard.py`).
- Fast path (A, B, D, E) and agent (C, F) against E12 and A41 rerun on the same
  code. Cached LLM replies are reused where the context did not change.
- int8 against fp32: answers must not depend on the export.

#### Result for lupe, 2026-12-28 (dev, measured)

The whole system (router, fast path, agent) on all 251 dev questions, bge and
lupe on commit `3aad3c0`, thresholds 0.9 and 0.9 for lupe. Runs in
`eval/reports/`: bge `A41-dev-20261228T111828Z` (groups C, F) and `...T111830Z`
(A, B, D, E); lupe `A41-lupe-dev-20261228T111833Z` and `...T112548Z`.

| Metric | n | bge | lupe | Difference, one-sided 95% lower bound | Rule |
|---|---|---|---|---|---|
| Fine accuracy, A to C | 155 | 0.968 | 0.974 | +0.006, 0.000 | above −0.05: met |
| Total fine accuracy, F | 40 | 0.925 | 0.925 | 0.000, −0.067 | above −0.05: not proven |
| Refusal, E | 21 | 1.000 | 1.000 | 0 | at least 0.90: met |
| Citation recall, A, B, D | 163 | 0.963 | 0.969 | +0.006, 0.000 | none |
| Citation precision, A, B, D | 162 | 0.799 | 0.793 | −0.006, −0.027 | none |

- Three questions change verdict. B045 and F006 are now right; both models had
  the right clause first, so this is the other context or the LLM, not better
  ranking. F007 is now wrong because of lupe: it scores four near-identical
  clauses on overweight loads 1.0 and puts the right one third.
- On F, one question gained and one lost is enough to miss the margin with
  n = 40. It means "not proven", not "worse".
- The thresholds were picked on this dev set, so the result is a little optimistic.

#### Result for seed 2, 2027-01-02 (dev, measured)

All 251 dev questions, thresholds 0.6 and 0.6, pool 10 (agent 20). `src/` is the
same as in the bge and lupe runs, so the three compare question by question. Runs:
`A41-distill-2-dev-20270102T022225Z` (C, F) and `...T022958Z` (A, B, D, E).

| Metric | n | bge | lupe | seed 2 | Seed 2 minus bge, lower bound | Rule |
|---|---|---|---|---|---|---|
| Fine accuracy, A to C | 155 | 0.968 | 0.974 | 0.961 | −0.006, −0.033 | above −0.05: met |
| Total fine accuracy, F | 40 | 0.925 | 0.925 | 0.925 | 0.000, −0.069 | above −0.05: not proven |
| Refusal, E | 21 | 1.000 | 1.000 | 1.000 | 0 | at least 0.90: met |
| Citation recall, A, B, D | 163 | 0.963 | 0.969 | 0.975 | | none |
| Citation precision, A, B, D | 162 | 0.799 | 0.793 | 0.791 | | none |

- Seed 2's better ranking (step 4) does not show in the answers: 186 right of 195
  against 188 for lupe and bge's 187. Differences this small are noise.
- Of the questions that became wrong, C004 and C006 were replayed: every row had a
  rerank score of 0.94 or more, so the LLM's choice of rows and wording decided, not
  the threshold. Thresholds stay.
- **On F one question lost and one gained already misses the margin**, so the test
  (also 40 questions) can end in "keep bge" with equal accuracy. Known before the run.

#### int8 against fp32 for seed 2, 2027-01-02 (dev, measured)

On the candidates the system reranks (6,970 pairs), the int8 score is off by 0.16 or
less for 95% of pairs and by 0.50 at most. **The ranking does depend on the export:**
the first passage changes for 9 of 176 fast-path questions and 12 of 228 agent
lookups. Its quality does not: the right one is first in 142 against 144 (fp32) of
154 questions, and 175 against 173 of 228 lookups. The answers were not rerun with
fp32. Every result here is for int8, the export that would be served.

### Step 6. One test run, then ship

Commit model, thresholds, pool and analysis script first. Then one test run per
finalist, with the references rerun on the same commit. Decision rule:

1. Fine accuracy: one-sided 95% lower bound of the paired difference to E12
   above −5 points (cluster bootstrap); same rule for total fine accuracy of
   the agent on group F.
2. Refusal recall on group E at least 90% (SPEC §1.5).
3. Rerank time at most 50% of bge.
4. Among those that pass: the trained model if it beats the best ready-made one
   on accuracy at similar speed or on speed at similar accuracy; otherwise the
   ready-made one. If none passes, keep bge and report that.

#### Frozen before the test run, 2027-01-02

`eval/rerank_choice.py` holds the rule; its tests were written by Codex from the
rule before the script was seen. What the four lines above leave open is fixed here:

- Reference: the whole system with bge (A41), rerun on the same commit. Its fast
  path is E12. Runs: A41, A41-lupe, A41-distill-2, on all 145 test questions, one
  after the other (two at once hit Azure's token limit on dev).
- Fine accuracy pools groups A to C (76 questions), as on dev; F is checked alone.
- Rerank time is the ratio in `M10-distill-dev-20270102/time.json`, tied to the
  weights by name.
- "Beats" in line 4 is more right answers on A to C plus F; a tie takes the
  ready-made model. It picks a model and proves no difference.
- The runs may differ only in the reranker and its thresholds, and hold the whole test
  split; the script refuses anything else.
- A run with an infrastructure error gives no verdict. A run that stops half way is
  started again in full; a finished one is never repeated.

#### Result, 2027-01-02 (test, measured)

| Test, one run each (2027-01-02, `ededb24`) | bge (served) | lupe | seed 2 | Rule |
|---|---|---|---|---|
| Fine accuracy, A to C (n=76) | 0.974 | 0.974 | 0.974 | |
| minus bge, lower bound | | 0.000 | 0.000 | above −0.05: both meet it |
| Total fine accuracy, F (n=40) | 32 right | 33 right | 33 right | |
| minus bge, lower bound | | +0.025, **−0.051** | +0.025, **−0.104** | above −0.05: **neither** |
| Refusal, E (n=11) | 1.00 | 1.00 | 1.00 | at least 0.90: both |
| Rerank time against bge | 1.00 | 0.31 | 0.30 | at most 0.50: both |

**Verdict: bge.** No run had an infrastructure error. Details and limits:
`docs/results.md`, "Smaller reranker". The rule was not touched and nothing was run again.
Lupe's bound is no near miss: with 200,000 draws instead of 1,000 it is −0.061. One
bge configuration against itself (three dev repeats, `A41-dev-20261225T065810Z`, an
older prompt) fails the F check once in each of the three pairs, so the check had little
power from the start; that should have been looked at before the run.

Then, each with the user's OK: push the model image, open the PR, deploy,
publish on HuggingFace. Production rerank time is read from the Langfuse stage
timings of normal use, so measuring does not spend the web quota.

#### Running step 4 on Kaggle

Upload `rows.jsonl` and `models/distill_reranker.py` as a private dataset; notebook
with GPU and internet on. One GPU only: the loss is not written for DataParallel.

```
!pip install -q "sentence-transformers==6.3.0" "transformers==5.17.0" "huggingface-hub<2" datasets accelerate
!CUDA_VISIBLE_DEVICES=0 python /kaggle/input/<dataset>/distill_reranker.py --rows /kaggle/input/<dataset>/rows.jsonl --out /kaggle/working/out
!rm -rf /kaggle/working/out/checkpoints-*
```

2026-12-28: the private notebook `m10-distill-reranker` was submitted on Kaggle and was
still waiting for a GPU. Colab is the parallel route: `models/distill_colab.ipynb` runs
the same script one seed at a time and saves each to Drive, so a disconnect costs one
seed at most. Its save and resume logic was tested with a stand-in script, not on Colab.

2026-12-28, first GPU run (Colab T4): the teacher scored all pairs in under 5 minutes and
dropped 32 of 4,351 rows; seed 0 then ran out of memory at step 88 of 2,922 with batch 8.
The default is now 4: its heaviest step holds about 15,700 padded tokens (measured over 5
shuffles), against 34,500 for batch 8. The copy queued on Kaggle still uses 8.

Bring back `out/report.json`, `out/teacher.json` and the `out/seed-*` folders.
Smoke-tested on this laptop's CPU with 12 rows and another teacher; not yet on a GPU.

2026-12-28, the full run on Colab (T4, batch 4, 3 epochs; 3,898 rows to train, 421
held out; `report.json` in the output folder). Agreement is with bge, on held-out
generated rows; it does not say how often a model is right.

| | Before (lupe) | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|---|
| Same top passage as bge | 0.926 | 0.979 | 0.962 | 0.967 |
| Same order of a pair as bge | 0.845 | 0.913 | 0.913 | 0.914 |
| Held-out loss | 4.82 | 0.854 | 0.847 | 0.853 |

2027-01-02: all three exported. fp32 equals torch on the 3 probe texts; int8 is off by
at most 0.039, 0.054 and 0.062.

After it is back in `data/processed/rerank/kaggle/out/`, for each seed N:

```
uv run --group embed --group ingest python models/export_rerankers.py distill-N
uv run python eval/rerank_bench.py score --model distill-N
```

then `time` (alone) and `report --reference eval/reports/<the E12 dev run>` as in
step 1. The report compares each `distill-N` with bge and with the original lupe.
The export was tried with lupe's own files as a stand-in seed: same int8 scores.

## Risks And Recovery

- **The test is small.** About 76 fast-path questions carry a fine, so a net
  loss of 2 already fails rule 1 (−2.6 points, lower bound about −5.7) and a net
  loss of 1 passes. A fail can mean "not proven", and is reported that way.
- **Refusals break silently** when the score scale changes. Covered by a
  per-model threshold and the group E check; dev has only 21 E questions.
- **The agent gets worse while the fast path looks fine**, since both share the
  reranker. Both are measured. Fallback: bge for the agent, at the cost of
  keeping two models in memory.
- **The student copies bge's mistakes.** Filters in step 3; beating bge is not
  expected, matching it is the goal.
- **Users notice little:** about 1.1 to 1.7 s of a 6.5 s median. Image size,
  memory and cold start are measured too, since the model file is about 4 times
  smaller.
- **Rollback:** the current image and its model digest stay available; revert
  the PR and redeploy.

## Progress

- [x] 0. User approves this plan (steps 1 and 2; training is decided after step 2).
- [x] 1. Offline ranking benchmark reproduces bge's numbers.
- [x] 2. Table of ready-made models. **Stop: user decides on training.**
- [x] 3. Training data, leakage test, user reads 50 samples.
- [x] 4. Distillation, 3 seeds, dev comparison. Finalist: seed 2.
- [x] 5. Finalists through the full system on dev; thresholds and pool fixed:
  lupe 0.9 and 0.9, seed 2 0.6 and 0.6, pool 10 for both.
- [x] 6. Pre-registered test run, results, model image, PR, deploy, model card.

## Decisions

- 2026-12-28: The user chose M10 over M9b.
- 2026-12-28 (auto): add two November 2026 models (Horizon, Lupe) to the
  roadmap's baselines; they are the closest to a ready-made answer.
- 2026-12-28 (auto): add "no reranker" as a floor, because the measured gain of
  the reranker on v1 test sits inside overlapping CIs.
- 2026-12-28 (auto): exclude whole provision families of dev and test gold from
  training sources, stricter than the roadmap's near-duplicate removal, so the
  test measures provisions the model never trained on as answers.

- 2026-12-28 (auto): the agent path is judged by Hit@1, not Recall@5, which is
  at its ceiling with no reranker.
- 2026-12-28 (auto): PhoRanker's words are segmented with pyvi, already a
  dependency, instead of the VnCoreNLP (Java) its card names.

- 2026-12-28: The user chose the `point` leakage rule for dev: only the exact dev
  provisions and the same act elsewhere are excluded; test excludes whole clauses.
  It replaces the 2026-12-28 (auto) family rule for dev.

- 2027-01-02: The user asked to finish the remaining steps. Push, PR, deploy and
  publishing still need a separate OK. No reason given.
- 2027-01-02: The user chose Codex as test-author and skeptic
  (`docs/decisions/0006-codex-roles.md`).

- 2027-01-02 (auto): seed 2 is the trained finalist, by Hit@1 on both paths; pool
  stays 10, since 20 adds one question's Recall@5 and doubles the rerank work.

- 2027-01-02: The user asked this session to finish M10 ("làm cho tôi tới khi hoàn
  thành M10 đi"), which also moved the lead here. No reason given. Push, PR, deploy and
  publishing still wait for their own OK, as the plan says.
- 2027-01-02 (auto): how "beats" and the reference are read in step 6, see "Frozen
  before the test run"; fixed before any test run, so the numbers cannot steer it.

- 2027-01-02: The user chose (b), lupe on the fast path and bge in the agent: about
  1.5 s less per answer, the same verdicts on the 63 fines of A and B, against 142 MB more
  and a mix picked after the test, which must be stated. Improve step by step later.
  Record: `docs/decisions/0007-two-rerankers.md`. Push, PR, deploy and publishing seed 2
  still wait for an OK.

- 2027-01-02: The user approved pushing the lupe image to GHCR, pushing the branch and
  opening the PR to `main`. Merge and deploy are not covered.

- 2027-01-02: The user approved the merge of PR #44 (deploys the API) and publishing
  seed 2.

## Discoveries

- 2027-01-02, Codex skeptic on the test protocol, before any test run: 6 findings, all
  confirmed and fixed with tests. The main ones: a tool's backend failure counted as an
  ordinary answer and not an infrastructure error; the choice script accepted dev runs,
  incomplete runs, and other thresholds or models; a finalist could be rerun with
  `--allow-test-rerun`; an unscored group E question raised the refusal rate.
- 2027-01-02, Claude Sonnet on the branch code: nothing high or medium; the served API
  behaves as on `main`; no test question in the training rows. Fixed: a run now
  records the hashes of the corpus and the violation records and the ONNX precision,
  and the choice script compares them. The three test runs predate that; the files'
  dates show no change since 2026-12-28, and all three used the int8 default.
- 2027-01-02, Codex on the conclusions: 5 findings, all recomputed and right (the
  launcher marked the answer "unchecked" for the order of its last lines). Corrected:
  lupe's "near miss", the power claim, "training did not improve the answers", and the
  costs of option (b).
- 2027-01-02, first dev run of the served mix: group F fell from 37 to 35 of 40. Both
  questions (F032, F035) were agent fallbacks answered by lupe. Questions routed to the
  agent now keep bge on every path, and F is 37 again. Found beside it: the API's agent
  would have searched provisions with lupe whenever `/mcp` is on.
- 2027-01-02: `tt_run.sh` also refuses a worktree that holds the tracked
  `.env.example`. Way around: leave it out with a sparse checkout.

- 2027-01-02: `tt_run.sh` (tientien-mode 0.10.0) stops with "paths are ignored" when
  an ignored `.env` lies in the repository root, because `git add` reports a file that
  an exclude pathspec names. Way around: `--cwd` with a linked worktree, which has no
  `.env`.
- 2027-01-02, Codex skeptic on the distillation and benchmark code (7 findings, each
  checked on the real files). Fixed with tests: the report compared a trained model on
  pool 20 or 30 with lupe on pool 10, and accepted timings of other weights under the
  same name. No published number used either.
- Same review, confirmed: 133 of the 141 held-out source passages also appear in
  training as negatives (9 held-out questions too), so the agreement table in step 4
  reads high. Dev is not affected by this. Do not quote it as a result.
- Same review, limits kept: speed is measured on a pool of 10 only, so a larger pool
  needs its own timing; the agent's Hit@1 accepts any gold provision of the question
  for each lookup; picking one of three seeds on dev makes its dev numbers optimistic,
  so only the test run decides.

## Needs your input

- [x] 2027-01-02: What should the API serve? Answered 2027-01-02: (b). (a) bge everywhere, as the rule says;
  close M10. (b) lupe on the fast path only, bge in the agent. On test lupe's fast
  path gave bge's verdict on all 63 fines of A and B and refused all of E; it lost one
  citation (D009) and gained one (B057). Saves about 1.5 s of a 6.5 s answer
  (inferred: 0.31 of 2.19 s). Costs: a second model in memory (142 MB file); the agent
  still meets lupe when it falls back to the fast path (3 of 53 questions with bge); and
  it is a combination picked after seeing the test, so not a pre-registered result. (c) a small model everywhere, after more
  evidence: several runs of F on dev or more F questions. Recommend (b).
  Blocks: model image, deploy.
- [x] 2027-01-02: Publish seed 2 on HuggingFace? Answered 2027-01-02: yes. Card draft: `models/distill-card.md`.
  Recommend yes, as an experiment with its limits stated. Blocks: nothing.
- [x] 2026-12-28: Approve this plan? Answered 2026-12-28: steps 1 and 2.
- [x] 2026-12-28: After the table, what next? Answered 2026-12-28: run lupe
  through the full system on dev first.
- [x] 2026-12-28: Train? Answered 2026-12-28: yes, from lupe, starting with a
  50-provision data pilot.
- [x] 2026-12-28: Reviewed by the user, another AI and a subagent. Read `data/processed/rerank/pilot/review.md` (50 samples): are the
  questions natural, and is the marked passage right? Blocks: the full data run.
- [x] 2026-12-28: Leakage rule for dev? Answered 2026-12-28: (a) `point`.
  Test stays fully excluded either way.
  Options: (a) `point`: only the exact dev provisions and the same act elsewhere are
  excluded; (b) `clause`: whole clauses, as first planned, 67 car and 5 motorbike
  acts left; (c) `none`: dev provisions may be trained on. Recommend (a): (b) cannot
  teach driving offences, (c) makes dev useless for picking a checkpoint. With (a),
  dev may read slightly high through sibling points; the test run is the proof.
  Blocks: the full data run.

## Validation

- Focused proof: unit tests for metrics, candidate files, leakage guard, export
  parity and per-model thresholds.
- Integration or end-to-end proof: dev and test reports under `eval/reports/`;
  a local API run with the new model; rerank stage time in production.
- Repository-required checks: `bash scripts/check.sh`.

## Result

- **Outcome partly met.** The goal was one small reranker proven not measurably worse. By
  the frozen rule no model qualified; the user chose a split (decision 0007): lupe for
  simple questions, bge for the agent.
- On Azure rerank fell from 2.19 s to 0.89 s (0.41, target at most 0.50), fast path p95
  from 8.0 s to 5.9 s. Three live questions answered correctly after the deploy.
- The distilled model is public:
  [vn-traffic-law-reranker-small](https://huggingface.co/tientien123/vn-traffic-law-reranker-small).
  It ranks better than its start model on dev; no gain in answers was seen.
- Next, if speed matters again: the call that understands the question (2.04 s, 41%).
  Before one small model serves everything: more group F questions.
