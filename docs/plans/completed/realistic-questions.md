# Execution Plan: correct answers on realistic questions

Date: 2026-12-28

## Status

Completed 2026-12-28 (PR #41, squash commit 2f1ff08). The data fault was fixed in
PR #42 (453335e). The recurring review has its own plan:
[weekly answer review](../active/weekly-answer-review.md).

The GitHub repo is public, so `eval/data/drafts-real/` (questions, answers, runs)
stays untracked.

## Outcome

Questions typed the way people type them get answers the law text supports,
measured on questions that were not used to find or fix the faults.

## Context

- Trigger: the user asked "vượt đèn đỏ và gây tai nạn giao thông thì xử phạt sao
  vậy" (trace b871bec8, 2026-12-28) and got a wrong answer in 29 s.
- The right clauses are 168/2024/NĐ-CP#D6.K10.b (car, 20 to 22 million, 10
  points) and #D7.K10.b (motorbike, 10 to 14 million, 10 points): one graver
  violation, not two fines added.
- Trace review: of 18 free questions, 13 right, 3 incomplete, 2 wrong (the one
  above and a helmet question, trace 4395b5ea).
- Why the benchmark missed it: all 311 fine questions carry a vehicle, 2 target
  a cross-reference clause, and every group F answer is a sum.
- Dev question A089 is the same fault; the agent failed it in all 3 dev runs.

## Scope

In scope: 40 realistic questions, the faults below, a before and after score.

Out of scope: clarifying questions and multi-turn (M9b), the reranker (M10),
rewriting benchmark v3, publishing the new questions.

## Approach

1. **Questions.** A subagent (Sonnet, medium) that sees no code, law, benchmark
   or known fault writes 40 questions: 10 each of `no_vehicle`, `consequence`,
   `compare`, `casual`. A seeded script splits them 20 `open` and 20 `sealed`,
   5 per kind. Answers for `open` are written now from the official text; the
   user approves them.
2. **Baseline.** Run today's system on the 20 open questions and read every
   answer.
3. **Fix**, tests first:
   - index the text a cross-reference clause points to (display unchanged);
   - teach the agent one graver violation versus two separate ones;
   - let the answer check accept one total per vehicle;
   - reject a claim of points or licence suspension with no source;
   - keep test runs from sending traces to Langfuse;
   - what the risk review finds, if the user agrees.
4. **Score.** Freeze the code. Only then open the 20 sealed questions, write
   their answers, get them approved, and run the old and the new system once.
   Rerun the old dev split for regressions.
5. Report the realistic score beside the benchmark, never mixed into it. Then
   resume M10 with both sets.

## Handoff notes for steps 2 and 3

Baseline:

- Score against `open-gold.jsonl`, by hand or with a judge the user can check.
  The existing fine-accuracy scorer reads only amounts and misses `must_not`.
- Run locally, not against production (each ask spends the user's daily quota).
  Keep Langfuse keys out of the run.
- Do not open `sealed.jsonl` (sha256 starts 0afd16d0870ef0d9).

Causes found so far (checked by running the code):

- Cross-reference: D6.K10.b and D7.K10.b do not name the act. For "gây tai nạn
  giao thông" they rank 39 and 32 in the fused list; `RERANK_POOL` is 20
  (`agent/backends.py`). 14 records are worded this way.
- Agent: `compute_total_fine` adds the accident clause to the base clause.
- Answer check: `guard.total_day` gives no total when rows hold several vehicle
  types, so per-vehicle totals are rejected. The same answer with the car rows
  only passes, though its amount is wrong: ship clause choice and check together.
- Dates: `retrieval/temporal.py` takes any "năm YYYY" as the violation date and
  misses "hồi 2024", "20/12/24", "t12/2024", "năm ngoái". No later step corrects
  it. Fixing dates must keep benchmark groups B and C unchanged.
- Licence: D18.K5.a, K7.b and K9.b have near-equal `behavior_text` and a null
  vehicle; the clause lead with vehicle and engine size is dropped by the
  extractor (`ingest/extract.py`).
- `generation/verify.py` checks only đồng, tháng and điểm.
- Traces: `tests/conftest.py` removes the Langfuse keys, but importing deepeval
  loads `.env` again (key present after the import). Likely cause of the fake
  traces and feedback; confirm before fixing.

A change to records or indexed text needs a production reload (`infra/README.md`,
temporary firewall rule) and the user's OK.

## After this plan: recurring review (agreed 2026-12-28, needs its own plan)

| When | What | Who |
|---|---|---|
| Always | Flag doubtful asks: judge on a sample, fallback, rejected, slow, thumbs down | machine |
| Weekly, monthly at the least | Review flagged asks plus about 10 random ones | user, list prepared by AI |
| On a wrong answer | Approved answer becomes a test, then fix, then measure | Claude, user approves |
| On a change of code, prompt or model | Run realistic questions and the old benchmark | machine |
| On a new decree | Update data, recheck affected expected answers | Claude, user approves |

- Tools: the Langfuse judge and one annotation queue (free plan; 30 days of
  data, so never review less than monthly). Check the judge against hand grades
  before trusting it. No new library.
- Tell web users that questions are stored to improve quality.

## Risks And Recovery

- The questions are still written by an AI. Mitigation: situation-first
  prompt, real questions from the user added when available.
- Twenty questions give wide intervals. They show kinds of failure, not a rate.
- Wrong expected answers spoil the score: each has the official text beside it
  and the user approves it.
- Looser answer check without better clause choice lets wrong totals through:
  ship both together.
- Rollback: revert the PR; the index change needs the old corpus reloaded.

## Progress

- [x] 1. Questions written, split, open answers approved by the user
  (`open-gold.jsonl`: `must` and `must_not` decide the score, `should` is only
  reported). `sealed.jsonl` stays unread until the freeze.
- [x] 2. Baseline on open questions: **10 of 20** right (graded by hand by the
  Lead against `must` / `must_not`; `runs/baseline/`). Wrong: R01, R08, R09, R16,
  R20, R21, R27, R28, R29, R38. R15 passes with a wrong car fine.
- [x] 3. Fixes with tests; independent review (Sonnet, fresh context, not
  cross-vendor): 9 findings, all fixed with regression tests. 17 of 20 on the open
  set (`runs/frozen/`), which the fixes were tuned on, so it is no result. Still
  wrong: R08 (no amounts), R28 (refused, score 0.486), R38 (no 10-day limit).
- [x] 4. Sealed questions opened after the freeze, scored; dev rerun.
  - Code frozen at `ddda125`.
  - Dev rerun, 251 questions, against `A41-dev-20261225T162152Z` (group C:
    `...T185516Z`): no material change. Fine accuracy A 0.972 → 0.986 (A089 now
    right), B 0.947 → 0.947, C 0.926 → 0.963, total fine F 0.950 → 0.925 (F009 up;
    F006, F012 down: the model picked a similar clause). Refusals and retrieval
    unchanged. Differences of one or two questions are noise. Cost 1.33 USD.
  - Sealed set opened; answers drafted from the law text before any system run
    (`sealed-gold.jsonl`, `sealed-review.md`). The user had another AI review them
    and delegated the decision to a subagent: 11 kept, 9 edited, all before any run
    (gold sha256 starts 8a7b97a6441ce43f).
  - Scored once each, about 0.67 USD: old system (`c8a2ad8`) **9 or 10 of 20**,
    new system (`ddda125`) **13 of 20**. Details in Result.
- [x] 5. Results recorded in `docs/results.md`; PR #41 merged 2026-12-28.

## Decisions

- 2026-12-28: The user chose this work before M10, and 40 questions written by a
  subagent, plus a second subagent (Opus, medium) that looks for other faults.
- 2026-12-28: The user agreed to the order: baseline, fixes, recurring review of
  real questions, then M10 (see "After this plan").
- 2026-12-28: Not adopted, after a survey of open-source repos: cached corrected
  answers (Dify; near-equal questions differ by date) and self-learning without
  approved answers (ACE). GEPA prompt search only once there are enough
  realistic questions.
- 2026-12-28 (auto): seal the second 20 until the code is frozen, answers
  included, so whoever fixes the system cannot tune to them.

- 2026-12-28 (auto): link an act to its accident Clause in code, from the points
  the Clause lists, instead of indexing the text it points to: exact, no new
  embeddings, no production reload.
- 2026-12-28 (auto): derive vehicle and engine size of licence records at load
  from the indexed Clause lead, for the same reason.
- 2026-12-28 (auto): the baseline showed two faults outside the list, fixed
  here because they break US-01 AC2 or the router's meaning: a question without
  a vehicle missed cars (R01, R08), and comparing two acts ran as a comparison
  over time (R21, R27).
- 2026-12-28 (auto): the question backs quantities the user gave, never a penalty.

- 2026-12-28: The user delegated the approval of the sealed answers to a subagent.
- 2026-12-28 (auto): do not fix the faults the sealed set showed on this branch. The
  score belongs to the frozen code; both sets are now open, so proving another fix
  needs new questions.

## Needs your input

- [x] 2026-12-28: Push the branch and open the PR? Recommend yes. Blocks: step 5.
  Answered 2026-12-28: yes, merged.
- [x] 2026-12-28: Fix the outdated clauses of Law 15/2012 (Result, "Data fault")?
  It needs a production reload. Recommend yes, on its own branch, before M10.
  Blocks: nothing here. Answered 2026-12-28: yes, PR #42.
- [x] 2026-12-28: Approve the 20 sealed answers in
  `eval/data/drafts-real/sealed-review.md`. Blocks: the sealed score (step 4).
  Answered 2026-12-28: delegated to a subagent (see Decisions).
- [x] 2026-12-28: SPEC §17.3 names no rule for two cases the code now decides: no
  points are deducted from a rider without a licence, and a graver accident
  Clause replaces the act it points to. Add both? Recommend yes. Blocks: nothing.
  Answered 2026-12-28: yes, both added to `docs/product/agent.md` §17.3.
- [x] 2026-12-28: Approve the 20 open answers in
  `eval/data/drafts-real/review.md`. Blocks: step 2.
  Answered 2026-12-28: approved with edits to R03, R27, R29 and optional notes.
- [x] 2026-12-28: Which faults of the risk review join this round? Options: (a)
  dates, licence records, facts outside the data; (b) all ten; (c) none.
  Recommend (a): the likeliest and most harmful. Blocks: step 3.
  Answered 2026-12-28: (a), and the baseline run (about 0.1 to 0.5 USD) is
  approved.

## Risk review (2026-12-28, subagent; "checked" = rerun by the Lead)

| # | Fault | Checked | Round |
|---|---|---|---|
| 1 | Any year in the question becomes the violation date ("sinh năm 2010") | yes | now |
| 2 | "Năm ngoái", "hồi 2024", "20/12/24", "t12/2024" read as today | yes | now |
| 3 | "No licence" records lose vehicle and engine size (2-4, 6-8, 18-20 million) | yes | now |
| 4 | Points totalled for a rider with no licence | yes | now |
| 5 | km/h, mg/l, days and "phạt tù" pass the answer check unsourced | yes | now |
| 6 | Death or serious injury answered as a plain fine | prompts have no rule; answer not run | now |
| 7 | Papers left at home: D48.K3.c (no fine if shown in time) may be missed | clause yes; answer not run | now |
| 8 | Impoundment (D48) not linked to violations | no | later |
| 9 | Overload: total ignores the per-person rule and points by percentage. The record does say "trên mỗi người", against the review | partly | later |
| 10 | Racing drivers (D35.K3, K4) have no record | yes | later |

## Validation

- Focused proof: a failing test first for each fault.
- Integration or end-to-end proof: before and after reports on both sets.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Sealed questions, one run per system, same data and script. Two graders worked on
answers in random order with the system names hidden: the Lead (Opus) and a
subagent (Sonnet). They agreed on 39 of 40 verdicts; the other is R25, old system.

| | Old `c8a2ad8` | New `ddda125` |
|---|---|---|
| Right, of 20 | 9 (Lead) or 10 (subagent) | 13 (both) |

- Now right: R07, R13, R26, R34 (and R25 for the Lead). Now wrong: R24 (the same
  Clauses were retrieved, but the answer left out the amounts).
- Not proof of an improvement: 5 or 6 questions changed, sign test p = 0.22 to 0.38.
- Both graders are AI, and the Lead wrote the fixes. No human has checked the
  verdicts.

Still wrong in the new system, by cause. Not fixed here:

| Question | Fault |
|---|---|
| R04, R06 | Refused although the law covers it. R04: Clauses for 5 to 10 km/h over the limit not retrieved. R06: rerank score 0.309, under the threshold |
| R14, R18 | Agent picks a similar but wrong Clause (R14 was closer before the change) |
| R22 | "Who pays more" is routed as a comparison over time, so expired decrees answer it |
| R30 | The user gets a false statement: that deducting points for the act ended on 2026-08-15. Correction, same day: it came from the fast path's fallback answer, not from the rejected agent answer |

Data fault: `data/processed/consolidated/15-2012-QH13.json` still serves the
original D125.K8 and D126.K4. Law 67/2020 (D1.K64.b, D1.K65.b) replaced them from
2022-01-01; consolidation listed both under `problems` and kept the old text. The
file lists 29 such entries from 10 amending Clauses, the others not reviewed.
