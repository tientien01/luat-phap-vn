# Execution Plan: M8 rule–sanction links and the post-M7 backlog

Date: 2026-12-08

## Status

Completed 2026-12-09. Track A merged in PR #32 (94cfbaf). Track B dropped
before it started (user, 2026-12-09; `docs/decisions/0002-drop-m8-rule-sanction-links.md`).

## Outcome

Two tracks, shipped as separate branches and PRs:

- **Track A (backlog):** the one unmet SPEC target is met: warm p95
  latency ≤ 8 s (SPEC §1.5) with no drop in fine accuracy against E11 on dev.
  The remaining M6b/M7 follow-ups are done or formally dropped.
- **Track B (M8, stretch):** about 50 common violations are linked to the law
  rule they break (`ref_type = 'sanctions_rule'`), with every link checked by
  hand. Answers to group D questions have a **Rule** section with a law
  citation and a **Penalty** section with a decree citation (US-09 AC1), and
  the ablation table gains an E4b row (SPEC §13 M8).

## Context

- Roadmap: `docs/roadmap.md` §13 (M8 row), §16 (*Z*, *M* not measured).
- M8 design: `docs/product/chunking.md` §5.5; US-09 in
  `docs/product/user-stories.md`; E4b row in `docs/product/evaluation.md`
  §11.3; Faithfulness and G-Eval in §11.2 and §11.5.
- Schema already has what M8 needs: `references_` has `ref_type`, `source`,
  `confidence`, `verified` and validity columns
  (`docs/architecture/data-model.md`); `src/luatgt/ingest/link_rules.py` is
  planned in `docs/architecture/repo-layout.md` and does not exist yet.
- Query time: `src/luatgt/retrieval/expand.py` `load_graph` skips laws
  (`"/QH" in doc`) and builds edges only from regex references in decrees.
- Corpus pairs (§5.5): Decree 100/2019 ↔ Law 23/2008/QH12; Decree 168/2024
  (+ 238/2026) ↔ Law 36/2024/QH15 (and 35/2024/QH15 for road rules).
- Eval set: `eval/data/luatgt-temporalqa-v2.jsonl` has 53 group D questions
  (35 dev, 18 test), and every one has a law in `gold_provision_ids`.
- Latency today (README): warm p50 14.2 s, p95 15.8 s on 20 dev questions;
  cause stated as two chat calls plus a CPU reranker. No per-stage
  breakdown has been recorded; README M5 notes (p50 3.1 s with cached
  rerank scores) point at the reranker.
- Existing per-IP limit: 10 asks/minute, 100/day (`RateLimiter` in
  `src/luatgt/api/main.py`).
- Follow-ups carried over: `docs/plans/completed/m6b-spa-azure.md` Result and
  `docs/plans/completed/m7-benchmark-release.md` Result.

## Scope

In scope, Track A (backlog):

- A1. Latency: per-stage timing, then the cheapest change that meets ≤ 8 s.
- A2. Wrong "not found" answers when the clause is in the context (seen on 3
  E11 test questions). Diagnosed and fixed on dev questions only.
- A3. Faithfulness and G-Eval (§11.2, §11.5), deferred since M3.
- A4. Global daily ask cap (cost guard).
- A5. Playwright e2e in CI.
- A6. Check the new period label in a browser.
- A7. §16 numbers: *Z* (hallucinated-citation rate) from existing runs; *M*
  (monthly cost) from Azure Cost Management.
- A8. `run_eval` refuses a test-split run from a dirty tree (turns the M7
  lesson "commit run folders first" into a check).
- A9. More-favorable-law note (§4.4, US-02 AC3): when the answer applies a
  past `as_of` and the current rules are lighter, the answer carries the
  note. No code or prompt produces it today (inferred from a grep).

In scope, Track B (M8):

- B1–B8 in Approach.

Out of scope:

- More than ~50 behaviors (§5.5: grow only after link precision is measured).
- New corpus documents; multi-turn chat.
- M6b infra follow-ups: health pings waking the replica, CSP `connect-src` and
  `API_URL` kept in step by hand, `VITE_DATA_DATE` from the corpus load,
  Postgres behind a VNet.
- Blog publishing (user).

## Approach

Order: Track A first, because latency is a missed SPEC target and M8 is a
stretch goal (Needs your input #1). A6, A7 and A8 are small and go first in
Track A.

### Track A — branch `fix/post-m7-backlog` (or one branch per item if small)

1. **A8** `run_eval`: refuse `--split test` when `git status --porcelain` is
   not empty. Test: a dirty-tree fixture makes it exit non-zero.
2. **A6** Period label: run the SPA locally, ask a group C question, take a
   screenshot. Fix only if it renders wrong.
3. **A7** *Z*: from the E11 v2 test run, the share of answers whose citations
   were dropped or rewritten by `generation/verify.py`, with a CI (reuse
   `eval/metrics` bootstrap). *M*: read the November bill from Azure Cost
   Management (user, or `az consumption` if allowed). Update §16 and README.
4. **A1** Latency, reasoned first, measured only where needed (the user
   wants to avoid long re-runs, 2026-12-08):
   - Prior evidence (inferred, not measured on E11): README M5 notes give
     p50 3.1 s / p95 4.5 s per question with cached rerank scores, and say
     live CPU reranking "adds tens of seconds"; live E11 is p50 14.2 s.
     So the CPU reranker is the likely main cost, the two chat calls a few
     seconds. Confirm once with per-stage timings on 20 dev questions run
     locally (~5 min, no API pacing); skip if the user prefers.
   - Split options by whether they can change answers:
     - **Output-preserving** (latency check only, no eval run): parallel
       retrieval and query understanding, batched or multi-threaded rerank,
       more vCPU on the Container App (cost).
     - **Output-changing**: (a) rerank fewer candidates; (b) skip the
       query-understanding chat call when rules already find the date,
       vehicle and intent (`has_date` exists); (c) a smaller deployment for
       query understanding. For each, first compute offline which questions
       change: (a) from the stored `retrieved` lists and cached rerank
       scores, whether the gold stays in the cut list and whether the top
       context sent to the model changes (seconds, no LLM); (b) from the
       stored `info` of E11 runs, whether rules give the same date, vehicle
       and intent. Regenerate only the changed questions and compare them
       with E11 on that subset (paired bootstrap, `eval/compare.py`); the
       unchanged questions keep their E11 answers.
   - Order: (a) first, then output-preserving options, then (b)/(c) only if
     still above 8 s.
   - A served configuration that changes answers becomes E12 and gets one
     full test run (§11.4, ~25 min); output-preserving changes need none.
     Then deploy and measure warm p95 on Azure (`eval/bench_api.py`).
   - Check first: the chat temperature (reusing answers assumes 0; if not,
     regenerate the changed subset plus a small unchanged control sample).
5. **A2** "Not found" with the clause in context: find the same failure on
   dev questions (the 3 test questions are only used to name the pattern),
   write probes, fix the prompt or the context order, check dev. No tuning
   on test.
6. **A3** Faithfulness and G-Eval with DeepEval (§11.5). Judge:
   gpt-4.1-mini (deployment `draft-mini`, already used for drafting; differs
   from the answer model gpt-4.1 as §11.4 asks); pinned and recorded per run.
   - Inputs: stored answers and retrieved ids of the B1, E3, E11 (and E12)
     test runs; the context text is rebuilt from the corpus at `as_of`
     (spot-check a few against traces). No new generation.
   - Calibration: ~30 answers across groups (B1 included), graded by the
     user; report judge–human agreement and Cohen's kappa. Proposed bar:
     ≥ 80% agreement. Below it: the in-house Vietnamese judge (claim split +
     per-claim check) on gpt-4.1-mini; still below: gpt-4.1, reported as
     "judge = answer model, possible self-bias".
   - Criteria (proposed, not yet confirmed by the user): (1) `as_of` stated
     by regex; (2) more-favorable-law note only after it exists (no prompt
     or code produces it today, inferred from a grep; US-02 AC3); (3) rule
     vs penalty moves to Track B; (4) disclaimer is always shown by the UI
     (US-02 AC3, `web/src/strings.ts`), so it is not judged per answer.
   - Report bootstrap CIs and paired vs B1; README and `evaluation.md`.
7. **A4** Global daily ask cap: 100 asks per UTC day (resets 07:00 Vietnam
   time), set by an environment variable so the user can raise it on days
   the link is shared without a redeploy; per-IP day limit lowered from 100
   to 20. One counter in Postgres per UTC day, 429 with a Vietnamese
   message once the cap is hit; the UI shows it. Security review (user input, cost).
8. **A5** Playwright in CI: run `web/e2e` against a mocked API in the web
   workflow (no Azure calls from CI).
9. **A9** More-favorable-law note: first probe a few dev group B questions
   whose penalty is lighter today, to confirm the note is missing. Then a
   deterministic rule after generation: for each cited violation, compare
   its structured fine at `as_of_used` with the one valid today (same
   behavior, existing structured records); if today's maximum is lower,
   append the §4.4 note in Vietnamese. No extra LLM call. Tests: lighter
   today → note; same or heavier → no note; `as_of` today → no note. Then
   G-Eval criterion 2 in A3 can be scored (deterministically, from the
   same rule's expected output).

### Track B — branch `feat/m8-rule-sanction-links`

1. **B1 Behavior list.** Pick ~50 violation provisions (clause or point
   level) in Decree 168/2024, plus their Decree 100/2019 counterparts: the
   group D gold first, then red light, alcohol, helmet, speed, lane, phone
   use and similar. Output: `data/links/behaviors.yaml` (committed).
2. **B2 Candidates.** `src/luatgt/ingest/link_rules.py`: for each behavior,
   the top 5 law Articles by embedding similarity, limited to the law valid
   in the same period (pairs in Context).
3. **B3 LLM judge.** "Does this behavior break the rule in this Article?" →
   yes/no + confidence; high → proposed, medium → review, low → dropped.
   Record judge precision before review (this is the §11.2 "rule–sanction
   link precision" number).
4. **B4 Manual review (user).** A review file like
   `eval/data/drafts-v2/review.md`: each proposed and medium link with both
   texts side by side; the user marks keep or drop. Only kept links get
   `verified = true`, `source = 'llm'` (or `'manual'` when the user adds one).
5. **B5 Load.** Write verified links to `references_` with the validity
   interval where both ends are valid (temporal consistency check, §5.5).
   Loader test: an unverified or temporally inconsistent link is not loaded.
6. **B6 Query time.** `expand.py` follows `sanctions_rule` both ways
   (violation → rule, rule → violation), only verified, only valid at
   `as_of`. Tests on a small fixture graph.
7. **B7 Answer format.** Prompt asks for a **Rule** section [law citation]
   and a **Penalty** section [decree citation] when both are in context;
   citation verification already covers law ids. Check the SPA renders both
   sections.
8. **B8 Eval.** E4b = E4 + links (the ablation row SPEC names) and
   E11 + links as the serving candidate; dev runs on all groups (no
   regression elsewhere) and group D citation recall for the law gold; then
   one test run each. G-Eval criterion 3 from A3. Update README tables,
   `evaluation.md` (E4b result), roadmap §13 M8 done, SPEC changelog.

## Risks And Recovery

- Latency options can lower accuracy: every option is gated on the dev
  paired bootstrap against E11; the served configuration only changes after
  its single test run.
- Tuning on test (A2): forbidden by §11.4; the plan uses dev analogues only.
- Wrong rule–sanction links give plausible wrong answers: only `verified`
  links are loaded; links carry validity; E4b is reported with its precision.
- Law 36/2024 vs 35/2024: some behaviors (road use) break rules in the Road
  Law, not the Traffic Order Law; candidates come from both 2024 laws.
- Judge and eval runs cost Azure OpenAI tokens (estimate in Needs your input
  #2); every run is logged with its cost.
- Recovery: each step is one commit on its branch; the DB load is
  re-runnable (`references_` rows with `ref_type = 'sanctions_rule'` can be
  deleted and reloaded); the deployed app changes only through the deploy
  workflow, so a revert of the merge restores it.

## Progress

Track A
- [x] A8. Dirty-tree guard on test runs (2026-12-08): `_dirty()` ignores
  `eval/reports/` (the M7 `dirty` records were only untracked dev run
  folders); taken once next to `commit`, it refuses `--split test` and is
  recorded; `rescore.py` uses it too. Tests `tests/test_run_eval_dirty.py`;
  `tests/conftest.py` stubs it elsewhere. Reviewer (Sonnet): 2 medium fixed
  (rescore kept the old check; `dirty` was read after the run), 3 low noted
  (only the literal `eval/reports` is excluded; tracked probe files there
  are hidden; a failing git reads as clean, `rev-parse` catches it first).
  `bash scripts/check.sh`: 891 passed, 12 skipped; mypy clean.
- [x] A6. Period label checked in a browser (2026-12-08, live demo, one ask
  "Mức phạt xe máy vượt đèn đỏ hiện nay và trước đây thay đổi thế nào?"):
  "Áp dụng từ ngày 01/07/2009 đến ngày 08/12/2026" renders above the answer;
  four periods and the timeline card match. No fix. Note: the label starts
  at the earliest corpus date (US-03 AC3), while the first period with a
  penalty is 2016.
- [x] A7a. *Z* measured (2026-12-08): `eval/citation_validity.py` (no LLM)
  re-parses stored answers; invalid = no such provision or not in force at
  `as_of` (group C: existence only). v2 test: B1 51/142 = 35.9% (CI
  26.4–45.8%), E3 0/107, E11 0/143 (upper bound 2.1%); v1 test: E1 0/63,
  E2 1/73, so provision-level chunks, not the date filter or E7, remove
  them. README and §16 updated. Reviewer (Sonnet): 1 medium fixed (first
  wording credited the date filter), 3 low fixed (split the two kinds,
  report unparsed mentions, group C note, zero upper bound).
- [x] A7b. *M* (monthly cost): `az consumption usage list` returns nothing
  for this Azure for Students subscription. The user read Cost Management
  (2026-12-08): $18.18 from 2026-12-01 to 2026-12-08, mostly Azure AI
  Foundry (OpenAI tokens), i.e. mostly the eval runs of these days, not
  serving alone.
- [x] A1. Chat temperature checked (0, `src/luatgt/llm/__init__.py`).
  Rerank timed locally (2 ONNX threads ≈ the 2-vCPU container; same 3 sets
  of 30 real chunks; noisy machine): 30 pairs at max 1024 tokens ≈ 15.6 s,
  15 ≈ 8.6 s, 10 ≈ 3.1 s; at max 512: 9.3 / 4.1 / 2.3 s; batching 30 pairs
  is slower (padding). With E7's cached-rerank p50 2.4–3.1 s for the rest,
  the reranker is the main cost (measured locally, not on Azure).
- [x] A1. Tooling (2026-12-08): `CachedChat` for dev runs (766beb5);
  `--rerank-pool N` dev option (5a1429a).
- [x] A1. Dev runs (2026-12-08): E11 rerun E11-dev-20261208T062025Z (fine
  acc 0.968), pool 15 E11-dev-20261208T064024Z (0.974), pool 10
  E11-dev-20261208T064253Z (0.974). Pool 10 minus E11: fine accuracy +0.01
  [-0.01, 0.03], group D citation recall -0.06 [-0.14, 0.00] (one question).
  Temperature 0 is not deterministic on Azure: the same E11 config gave 77
  of 211 different answers vs the M7 run, with per-group swings up to
  ±0.04; the pool runs reuse the rerun's cached replies, so their
  differences come only from questions whose context changed. Pool 15
  (~8.6 s rerank) cannot meet 8 s; pool 10 (~3.1 s) can.
- [x] A1. E12 = E11 + rerank pool 10 (config, API `rerank_pool=10`).
- [x] A1. Output-preserving options timed; (b)/(c) only if still > 8 s.
  skip: E12 met the target (p95 7.7 s ≤ 8 s on Azure), so no further
  latency work in Track A (2026-12-08).
- [x] A1. E12 test run E12-test-20261208T064825Z (2026-12-08): fine accuracy 0.96
  [0.92, 1.00]; vs E11 +0.03 [+0.00, +0.07] (a tie given the run-to-run
  noise); group D citation recall -0.06 [-0.17, 0.00], same sign as dev:
  laws sometimes rank below 10. Reviewer (Sonnet) on E12: 4 medium, fixed
  in 95284e9 (record the effective pool, pin the API pool, reject pools
  below k_context and on configs without a reranker) or documented (a
  relevant chunk at fused rank > 10 is no longer reranked; docs updated).
  README, §11.3, SPEC v0.17 updated.
- [x] A1. Deployed with PR #31 (883cfd0). Azure warm, 20 dev questions
  (`eval/bench_api.py warm --n 20`, 2026-12-08): p50 6.2 s, p95 7.7 s, max
  8.7 s; before: p50 14.2 s, p95 15.8 s. §1.5 target ≤ 8 s met (p95 by
  0.3 s; max 8.7 s). README and §16 updated.
- [x] A2. "Not found" pattern reproduced on dev and fixed.
  Diagnosis (2026-12-08, stored dev runs, no LLM; cause inferred): group B
  questions with a past date refuse although the gold is at context rank
  1–3: B082 4/4 independent v2 runs, B051 3/4, B035 1/4 (14/14 in v1).
  Every passage shows a validity line ending before "today", and eval
  passes no `as_of`, so the prompt's date line is absent; the refusal rule
  ("không có quy định nào làm căn cứ") reads an expired rule as no basis.
  2 of the 3 named test questions have the same shape. All 12 group E
  model refusals in E11 dev are correct.
  Probes (20 dev ids, twice each): a system-prompt sentence "expired today
  is still a basis" fixed B082/B051/B035 but made E027/E031 answer
  instead of refuse; its first half alone still broke E027/E032. Variant
  B kept the v1 system prompt and adds "Thời điểm áp dụng: dd/mm/yyyy" to
  the user message when the question names one past day and no date was
  picked (prompt answer-v2, 70d3cff); its one miss, E032, has a prompt
  byte-identical to v1, so that flip is Azure noise.
- [x] A2. Fixed (2026-12-08, 70d3cff; dev only). The line changes 57 dev
  prompts, all group B. E12 + answer-v2 on those 57
  (E12-dev-20261208T074159Z) vs E11-dev-20261208T062025Z: fine accuracy
  0.947 → 1.000, +0.05 [0.00, 0.12], fixed B045/B051/B082, broke none;
  citation recall +0.05 [0.00, 0.12]; citation precision +0.02 [-0.03,
  0.08]. One run; base has no rerank pool, so precision flips may be pool
  or noise. `run_eval --ids` added for dev subsets. Test run: Needs your
  input #3. Reviewer (Sonnet): no high; 2 medium fixed in 4ab8bff
  (unknown `--ids` now fail; the record stores `ids`); low noted: B0/B1
  records say answer-v2 though their messages equal v1 (they never pass a
  date); "today" is `date.today()` in the API and the dataset's max
  `as_of` in eval (existing); edge tests added (long date form, today,
  span from a past day).
  Test run (2026-12-08, user option a): E12-test-20261208T081112Z (E12 +
  answer-v2) vs E12-test-20261208T064825Z (answer-v1): no difference on
  any metric (fine accuracy 0.96 both, paired diff 0.00 [0.00, 0.00]);
  B048 and B078 were already answered in the earlier E12 run, A088 still
  refuses (another pattern). The dev gain does not show on test. A first
  attempt omitted `--dataset` and ran on the v1 test split
  (E12-test-20261208T080421Z, 62 samples), kept as a record, not reported;
  the dirty-tree guard (A8) then caught an uncommitted friction note.
- [x] A3. Judge calibrated; Faithfulness and G-Eval scored.
  Built (2026-12-08, b540120, 102a854, 0cf9038): Test-author (Sonnet)
  wrote `tests/test_judge.py` first (`states_as_of`, `calibration_sample`,
  `agreement` with kappa). `eval/judge.py` rebuilds each stored answer's
  prompt with the pipeline's own code (`Pipeline.period` / `Pipeline.prompt`,
  split out of `answer`; B1 via `messages`), so expansions and records
  match; a record count unequal to the run's is skipped, a corpus or
  violations hash mismatch is an error. Rows whose stored provision ids
  map to more than one chunk cannot be rebuilt and are skipped with the
  reason (B1 24/95, E3 2, E11 4, E12 4 of the answered rows): a run
  stores ids, not chunk text. DeepEval FaithfulnessMetric, judge
  gpt-4.1-mini (`AZURE_OPENAI_DRAFT_DEPLOYMENT`), faithful = score ≥ 0.5;
  criterion 1 (`as_of` stated) by regex. Reviewer (Sonnet): high 1 (the
  rebuild added the A2 line to answer-v1 runs; came from the Lead's merge)
  and medium 2–3 (skipped rows not recorded; one judge error lost the run)
  fixed in 41b228b; the rebuild follows each run's `prompt_version`.
  Calibration draw (2026-12-08): 30 answers (A 17, B 6, C 2, D 4, E 1;
  B1 11, E3 9, E11 10), judge $0.10; 30 of 278 answers could not be
  rebuilt (ambiguous chunk), listed in the sheet header. Waiting for the
  user's grades in `eval/data/judge-calibration.md`.
  Calibration (2026-12-08, user's 30 grades, in-sample): DeepEval
  agreement 0.733, kappa 0.216, failed (≈2 claims per Vietnamese answer;
  "borderline" counts as faithful). §11.5 fallback, an in-house Vietnamese
  claim-level judge (`--metric vn`, gpt-4.1-mini, prompt written once from
  the user's five grading rules: same behavior, same subject, Article
  visible, nothing outside the context, whole chain): 0.800, kappa 0.552
  (bar met, no margin; 2 of its 6 misses reject dates that appear only in
  the question). Reviewer (Sonnet): high 1 fixed in 9cd8c5e (the summary
  averaged claim support instead of the calibrated faithful rate); counts
  of n/a, skipped, errors and zero-claim rows now reported.
  Test faithful rate [95% CI] n (108c24b): B1 0.24 [0.14, 0.34] 71 (24
  skipped: an easier subset), E3 0.84 [0.77, 0.92] 90, E11 0.77 [0.68,
  0.86] 87, E12 0.82 [0.74, 0.90] 89; E3/E11/E12 overlap. Group B E11 0.46
  vs E12 0.64 is likely mostly the judge's date strictness (E12's
  applied-date line puts the date in context). Criterion 1 by regex per
  row; 2 fires 0 times (A9); 3 is Track B; 4 is always shown by the UI.
- [x] A4. Daily ask cap (2026-12-08). Test-author (Sonnet) wrote
  `tests/test_daily_cap.py` and `web/src/dailyCap.test.tsx` first. Global
  cap 100/UTC day (`LUATGT_ASK_PER_DAY_TOTAL`) counted in Postgres
  (`ask_days`, atomic conditional upsert in `PgStore.take_ask`, table created
  on first use); without a DB (tests, local) an in-memory counter. Per-IP day
  limit 20; the per-IP check runs first, so its refusals spend no global ask.
  UI: a Retry-After over 2 minutes shows "Đã hết lượt hỏi hôm nay, thử lại sau
  N giờ." Security review (Sonnet): medium 1 fixed (the in-memory counter
  reset on scale-to-zero and on env changes, which create a new revision);
  medium 2 accepted (5 IPs, or one client rotating IPv6 addresses, can use
  the day's cap: a global cap trades availability for a bounded bill);
  low 3 accepted (an ask that fails mid-answer still counts). DB test run on
  a throwaway pgvector:pg16 container (3 passed); CI has no Postgres, so it
  skips there. `bash scripts/check.sh`: 910 passed, 13 skipped.
- [x] A5. Playwright in CI (2026-12-08, 1228fff): `web/e2e/mockApi.ts`
  answers `/api/*` with `page.route` (the `ask-fine.json` fixture as SSE)
  when `E2E_BASE_URL` is unset or `E2E_MOCK=1`; the config builds and
  serves the SPA on :4173; CI web job installs chromium and runs `npm run
  e2e`. Local: lint clean, 56 unit tests, build, e2e 3 passed 1 skipped
  (demo). Not yet run on GitHub; retry/error SSE events not exercised.
- [x] A9. More-favorable-law note. Design finding (2026-12-08, before
  tests): the past and current rules for one behavior are usually different
  provisions in different decrees (100/2019 → 168/2024), with no stored link,
  so "the same behavior today" needs a lookup, not an id match. Candidate:
  reuse the E11 comparison path (records over [as_of_used, today], which
  already builds the UI's period timeline) and compare the oldest and the
  newest period's fine_max. Cost to check first: a second records lookup per
  dated question (latency, now p95 7.7 s vs 8 s). Also likely rare: 168/2024
  raised most fines, so "lighter today" may hit few questions; count it on
  dev records offline before building.
  Offline count (2026-12-08, measured, no LLM): of 57 dated dev questions
  with a decree change between `as_of` and today (all group B), today's
  fine_max is lower in 0, the same in 1 (B082), higher in 56; test group B:
  0 / 1 / 27. Dated questions never reach today's record (E11 widens the
  period only for undated compare questions, `generation/generate.py`
  179-188), so the rule would need an in-process BM25 lookup over records
  valid today (`_lookup` query mode, no DB or LLM call). Parked: Needs
  your input #2; user chose (a) build it.
  Built (2026-12-08, fd80039..4e06715): Test-author (Sonnet) wrote
  `tests/test_favorable_note.py` first; `generation/favorable.py` appends
  the §4.4 note after verification when the period ends before today and a
  cited record (not a refusal, not an uncited answer) has a record valid
  today for the same vehicle, most similar by Jaccard over pyvi words
  (≥ 0.45), with fine_max lower and fine_min and suspension not higher.
  Reviewer (Sonnet): 2 high fixed (an uncited or refusal answer got the
  note through a fallback the first tests required; contract corrected by
  the Lead, tests revised), medium fixed (strictly lighter; records
  tokenized once at build: 3.6 s once, 6.4 ms per request). Threshold
  data: the most similar record is the true pair in 57/57 dev B
  behaviors (min Jaccard 0.50); a second candidate reaches 1.00 in 2, so
  ranking, not the threshold, separates them. Offline count: 0 notes on
  E11/E12 dev and test. API `done` carries the note; the web renders it.

Track B
- [ ] B1. Behavior list. Dropped (2026-12-09).
- [ ] B2. Candidate generation. Dropped (2026-12-09).
- [ ] B3. LLM judge; precision before review recorded. Dropped (2026-12-09).
- [ ] B4. User review of every link. Dropped (2026-12-09).
- [ ] B5. Load verified links with validity. Dropped (2026-12-09).
- [ ] B6. Expansion follows `sanctions_rule`. Dropped (2026-12-09).
- [ ] B7. Rule + Penalty answer format. Dropped (2026-12-09).
- [ ] B8. E4b and E11+links on dev, then test; docs updated. Dropped (2026-12-09).

Track A branch review (Sonnet, 2026-12-08, `main...HEAD` code): no high,
nothing merge-blocking. Medium: (1) `ask_days` is created at the first ask
by the API's DB role; if that role cannot create tables every ask returns
500: check the role or run the DDL once before deploy; (2) the judge
would count the A9 note as unsupported: fixed, it strips the note; (3) a
clause-level citation marks every point under it as cited, so a heavier
old point the answer did not discuss could trigger the note (fires 0
times today; known limit). Low: cold start +3.6 s (pyvi), streamed tokens
lack the note (the SPA shows `done`), the build runs twice in CI.

## Spend log (Azure OpenAI, Track A cap $6)

Prices used: gpt-4.1 $2/M input, $8/M output tokens (from memory; matched
the 2026-12-07 bill). Totals from each run's `usage`.

- 2026-12-08 E11 dev rerun: 510,886 in + 33,369 out = $1.29.
- 2026-12-08 E11 dev pool 15: 166,705 + 5,929 = $0.38.
- 2026-12-08 E11 dev pool 10: 159,669 + 5,844 = $0.37.
- 2026-12-08 E12 test: 244,591 + 16,407 = $0.62.
- 2026-12-08 A2 probes (20 dev ids; answer-v2 sentence ×2, variant A ×2,
  variant B ×2): $0.22 + $0.33 = $0.55.
- 2026-12-08 E12 + answer-v2 on 57 dev ids: 123,800 + 4,957 = $0.29.
- 2026-12-08 A3 calibration judge (gpt-4.1-mini, 30 answers): $0.10.
- 2026-12-08 E12 + answer-v2 test, v1 split by mistake: 149,355 + 10,082
  = $0.38.
- 2026-12-08 E12 + answer-v2 test, v2: 244,464 + 16,756 = $0.62.
- 2026-12-08 A3 vn-judge calibration $0.06; vn scoring of 4 test runs:
  908,991 + 145,212 tokens on gpt-4.1-mini = $0.60.
- Total so far: $5.26 of $6.

## Decisions

- 2026-12-08 (auto): one plan file for both tracks, two branches — the user
  asked for one plan; AGENTS.md wants one branch per milestone.
- 2026-12-08: latency work reasons from existing data first and re-runs
  only the questions whose output changes (user asked to avoid long
  re-runs); a full test run only for a served configuration that changes
  answers.
- 2026-12-08: Track A before Track B (user).
- 2026-12-08: Track A spend capped at $6 of Azure OpenAI tokens (user);
  stop and report before exceeding it.
- 2026-12-08: A9 (more-favorable-law note) added to Track A (user).
- 2026-12-08: global cap 100 asks/day (env var), per-IP 20/day (user);
  worst case ~$18/month at $0.006/ask.
- 2026-12-08: A3 is built (not dropped); judge is gpt-4.1-mini, the
  existing `draft-mini` deployment (user).
- 2026-12-08: the user has about $80 of Azure credit left for all remaining
  months; every token spend and the daily cap are sized against it.
- 2026-12-08 (auto): the served configuration after M8 is picked on dev, as
  in M7 (E10, E11).
- 2026-12-08: A9 is built as a deterministic rule with unit tests, though
  it fires 0 times on the benchmark (user, option a).
- 2026-12-08: E12 + answer-v2 gets one test run now; PR #31 counts as its
  own milestone (user, option a).
- 2026-12-08: the user grades the 30-answer calibration sheet (A3).
- 2026-12-08: open the Track A PR as soon as Track A is done, without
  asking again (user).
- 2026-12-09: Track B (M8 rule–sanction links) dropped (user). The eval set
  has 0 questions whose gold needs both a law and a decree (group D gold is
  law-only, A–C decree-only), so E4b could not show a gain without new
  questions, and group D law citations are already near ceiling (E12 test
  18/18 law cited, citation recall 0.94; E11 dev 32/35). Decision 0002.

## Needs your input

- [x] 2026-12-08 — **Your time for M8 review (B4).** Moot: Track B dropped
  2026-12-09. §5.5 needs every link
  checked by hand: about 50–100 links, each a decree clause next to a law
  Article, maybe 1–2 hours. Options: (a) you review all; (b) cut to ~25
  behaviors. Recommend (a): the SPEC asks for ~50 and 100% verified. Blocks:
  B4–B8.
- [x] 2026-12-08 — **A9 more-favorable-law note.** SPEC §4.4 asks for it,
  but on the benchmark it would fire 0 times (168/2024 raised or kept every
  fine). Options: (a) build it anyway as a small deterministic rule with
  unit tests (lighter → note; same/heavier → none), ~1 step, a few ms per
  dated question, risk of a wrong behavior match; (b) drop it and record a
  decision that the SPEC rule is unmet because no lighter case exists in
  the corpus. Recommend (a): it is the SPEC rule and cheap; the risk is
  bounded by only matching a record with the same vehicle and a high
  overlap score. Blocks: A9.
- [x] 2026-12-08 — **Test run for the A2 fix.** answer-v2 changes served
  answers, and the plan gives such a change one test run (~$0.62).
  §11.4 says test runs at most once per milestone; E12 already had its test
  run on 2026-12-08 (PR #31). Options: (a) run test now for E12 +
  answer-v2 and report it as the Track A result (PR #31 counted as its own
  milestone); (b) no test run now; report dev only, and run test once at
  the end of M8 together with E11 + links. Recommend (a): the deployed app
  changes now, so its reported numbers should match what is served. Blocks:
  README/§11.3 update for A2 and the deploy.
## Validation

- Focused proof: unit tests per step (dirty-tree guard, link loader, expansion
  over `sanctions_rule`, daily cap); probes for the "not found" pattern.
- Integration or end-to-end proof: `eval/bench_api.py` warm p50/p95 locally
  and on Azure; dev runs with paired bootstrap vs E11; one test run per new
  configuration; Playwright e2e in CI; group D law-citation recall for E4b.
- Repository-required checks: `bash scripts/check.sh`; web `npm run test`,
  `npm run lint`, `npm run build`.

## Result

- Track A: done and merged (PR #31 for A1, PR #32 for A2–A9). Warm p95 meets
  SPEC §1.5 with E12; numbers in README.
- Track B: dropped, not built (decision 0002). Evidence: stored runs, no LLM
  calls; group D law-gold covered in citations on E4 dev 20/20, E11 dev
  32/35, E11 test 18/18, E12 test 18/18.
- Spend: $5.26 of the $6 Track A cap; none on Track B.
