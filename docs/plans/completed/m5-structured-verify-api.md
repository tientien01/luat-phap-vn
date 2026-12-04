# Execution Plan: M5 structured lookup, citation verification, API

Date: 2026-12-04

## Status

Completed 2026-12-04 (PR #22, squash commit `a31952f`, tag `m5`)

## Outcome

Roadmap §13 M5 "done when": Fine Accuracy measured for E6–E7, and
`/api/ask` works end to end. Concretely:

- `uv run python eval/run_eval.py --config E6|E7 --split dev|test` writes
  `eval/reports/<run_id>/` like E1–E5, with the paired difference vs B1 and
  vs the previous config.
- README results table gains rows E6 and E7, per group A–E, plus refusal
  precision/recall on group E (§11.2).
- `uv run uvicorn luatgt.api.main:app` answers `POST /api/ask` with the
  §9 response shape (answer, `as_of_used`, intent, citations, structured,
  confidence, `trace_id`) on a real question, using the E7 pipeline.

## Context

- SPEC: §5.3 structured violations ([chunking.md](../../product/chunking.md)),
  §6 `violations` table ([data-model.md](../../architecture/data-model.md)),
  §7.2 steps 1, 2a, 6 and §7.3 refusal
  ([overview.md](../../architecture/overview.md)), §9 API
  ([api-ui.md](../../product/api-ui.md)), §11.2–11.4
  ([evaluation.md](../../product/evaluation.md)), US-01, US-02 AC4, US-05,
  US-06 AC2 ([user-stories.md](../../product/user-stories.md)).
- Baseline: [M4 Result](../completed/m4-retrieval-ablation.md#result).
  E5 on test (62): fine accuracy 0.93, citation P 0.85, Recall@10 1.00,
  MRR 0.91, temporal P 0.90; dev after review fixes: fine accuracy 0.95.
  E5 is the base config for E6 (cumulative ablation, §11.3).
- Code today: the E pipeline lives in `eval/baselines/e.py`; the prompt in
  `eval/baselines/prompt.py`; citation and number parsers in
  `eval/metrics/answer.py` and `eval/metrics/numbers.py`; retrieval in
  `src/luatgt/retrieval/`; chat in `src/luatgt/llm/`. There is no
  `generation/`, `api/`, `db/`, nor `ingest/extract.py` yet. Chunks and
  consolidated versions are JSON under `data/processed/`; no Postgres.
- M4 deferred to M5: refusal by rerank-score threshold; API.

## Scope

In scope:

- Move the answer pipeline (retrieve → rerank → expand → prompt → chat)
  and the citation/number parsers into `src/luatgt/` so eval and API share
  one code path (§12 layout: `generation/`, `retrieval/`).
- `ingest/extract.py`: rule-based violation records from Point-level
  versions of the penalty decrees (100/2019 consolidated, 168/2024
  consolidated): vehicle type, behavior text, fine min/max, licence
  suspension, points deducted, other penalties; coverage report and a
  spot-check.
- `retrieval/query_understanding.py`: intent, vehicle type, rewritten
  query (LLM, JSON output); `as_of` stays with the measured M4 period
  parser.
- E6 structured lookup (`retrieval/structured.py`), E7 citation and number
  verification with one regeneration (`generation/verify.py`), refusal
  (§7.3: out-of-scope intent, rerank threshold tuned on dev, `as_of` out
  of range).
- E6/E7 configs in `run_eval`, dev runs, one test run per config, README.
- FastAPI app: `POST /api/ask` (non-streaming) and `GET /api/health`.

Out of scope:

- Postgres/pgvector, `/api/feedback`, Langfuse, SSE streaming, ONNX int8,
  Docker (M6; see Needs your input #1, #4).
- `/api/provisions/{id}/history`, `/api/violations` (no M5 consumer; the
  SPA in M6 needs them).
- M4 follow-ups (E4 without expansion citations, E3 dense-only, temporal P
  for C, header ablation), dataset v1.1, E4b (M8).
- More-favorable-law note (US-02 AC3) and timeline rendering (US-03): the
  answer text covers them; structured UI is M6.

## Approach

1. **Refactor, no behavior change.** Move `E.answer`'s body to
   `src/luatgt/generation/generate.py` (`answer(question, current, ...)`),
   the prompt to `generation/prompts.py`, `parse_citations`,
   `citation_attempts`, `REFUSAL` and `parse_amounts` to
   `generation/verify.py` (or a sibling), re-exported where eval imports
   them. Proof: done command green before and after; a test that E5's
   prompt for a fixed question and fake embedder is byte-identical.
2. **Extraction.** `ingest/extract.py` reads consolidated versions,
   keeps Points (and point-less Clauses) of the decrees' penalty Articles,
   and parses: vehicle type from the Article title (100/2019 Art. 5–7,
   168/2024 Art. 6–8 …; a table of Article → type per decree), fine range
   from the Clause lead ("Phạt tiền từ X đồng đến Y đồng"), suspension and
   points from the additional-penalty Clauses that name the Point
   (reuse `ingest/references.py` targets). Every amount must occur
   verbatim in its source text (§5.3 cross-check); misses go to
   `data/manual_review/`. Output `data/processed/violations.jsonl`, keyed
   by provision id + `valid_from`. Coverage report (share of penalty
   Points with a fine) and a 30-record spot-check like M2.
   `behavior_tags` (LLM) only if step 4 picks variant (b).
3. **Query understanding.** One chat call, JSON: `intent` ∈ {fine_lookup,
   compare_over_time, rule_question, out_of_scope}, `vehicle_type`,
   `rewritten_query`. Same deployment as generation unless #2 says
   otherwise. Cached per question for eval reruns.
4. **E6 = E5 + structured lookup.** Design fork settled on dev, not by
   asking: (a) attach the violation records of the context provisions
   (valid at `as_of`) as a structured block in the prompt; (b) §7.2 2a
   lookup by `vehicle_type` + behavior tags, records added to the context.
   Prototype both, run on dev, keep the one with higher fine accuracy
   (ties: (a), smaller). If (a) wins, the §7.2 wording diverges: flag it,
   PARK the SPEC edit.
5. **E7 = E6 + verification and refusal.** `verify(answer, context,
   records)`: every parsed citation exists in the corpus and is in the
   context (or its Article is), no unparseable citation attempt, every
   VND/month/point number in the answer occurs in a cited source or
   record. On failure regenerate once with the failure listed; still
   failing → `confidence: low` (answer kept, US-06 AC2). Refusal: intent
   `out_of_scope`, top rerank score below a threshold picked on dev
   group E (sweep, best refusal F1 without losing A–D fine accuracy),
   `as_of` before the corpus or after today → refusal text, no citations.
6. **Eval.** E6/E7 in `run_eval` (run record gains the QU prompt version,
   threshold, regeneration count). Dev runs for both, rescore,
   compare.py vs B1 and vs previous. Test once per config with the
   user's OK (§11.4). README rows, refusal P/R, latency p50/p95 per
   question (§11.2 system metrics, CPU).
7. **API.** `src/luatgt/api/main.py` (FastAPI, `uv add fastapi uvicorn`;
   httpx for TestClient in dev). Models and indexes load once at startup.
   Request validation at the trust boundary: question 1–1,000 chars,
   `as_of` ISO date or null, `stream: true` → 422 until M6. Response per
   §9; `trace_id` a UUID (Langfuse in M6). Tests with FakeChat and a fake
   embedder; one manual end-to-end call against Azure, pasted in the plan.
   Security review (user input, external LLM call).
8. **Close.** Result section, branch review, PR with the user's OK.

## Risks And Recovery

| Risk | Likelihood | Mitigation |
|---|---|---|
| Extraction rules miss clause forms (two fine ranges, "từ ... đến ..." split over lines, amended Points) | High | real-fixture tests per form; coverage + spot-check; misses to `manual_review/` |
| E6 adds nothing (E5 already 0.93–0.95) | Medium | report honestly with paired CI; the value may show on C or colloquial; still needed for US-01 AC4 |
| Number check rejects correct answers (rounded "8 triệu", totals) | Medium | reuse `parse_amounts` (handles "800 nghìn", "0,8 triệu"); measure the regeneration and low-confidence rate on dev |
| Threshold overfits dev group E (n small) | Medium | report counts, not "better"; test run once |
| Latency: QU call + regeneration + CPU reranker (~30–60 s/question on CPU, M4) | High for API | measure p50/p95; ONNX int8 is M6; API timeout documented |
| Azure cost of QU + regeneration over 117 + 62 questions × 2 configs | Low | cache per question; usage totals in run records |
| Test split overused | Low | `run_eval` guard; reruns logged in Decisions |

Recovery: every step is one commit on `feat/m5-structured-verify-api`;
revert the commit. Eval runs are append-only folders.

## Progress

- [x] 0. Branch, plan approved (Gate 1, user 2026-12-04).
- [x] 1. Refactor pipeline and parsers into `src/` (no behavior change):
  `luatgt.generation` (`Passage`), `.prompts`, `.citations`, `.numbers`,
  `.generate.Pipeline`; `eval/` re-exports. 533 tests green before and after.
- [x] 2. Violation extraction + coverage report (team mode: Codex
  Test-author 12 tests on `test/m5-step2` 1b2f515, merge waits for the
  user; Lead built 2c5e9bf; Codex review 10 findings, 9 fixed in 6b0da8b,
  1 kept, see Decisions). 2,268 records (100/2019 966, 168/2024 729,
  46/2016 573); fine coverage 1.0 of road penalty leaves; 43 provisions in
  `data/manual_review/violations.yaml`. Spot-check: pending (Needs your
  input #5).
- [x] 3. Query understanding (`retrieval/query_understanding.py`) and
  step 5's `generation/verify.py`, f7d3d86; Codex tests on
  `test/m5-steps3-5` (12 tests, pass after one fix: an invalid intent
  trusts nothing of the reply). Pipeline gains E6/E7 options.
- [x] 4. E6 variants on dev (after the citation-list fix, c6c0be1, and a
  rescore of every stored run, ca131c3): (a) vs (b) fine acc. −0.01
  [−0.06, +0.02], citation P −0.01 → tie → (a). E6(a) vs E5: fine acc.
  +0.02 [0.00, +0.06], citation P −0.05 [−0.09, −0.02] (answers now cite
  the additional-penalty Points too; gold lists only the main Point).
  Final E6(a) dev run on the fixed records: `E6-dev-20261203T191010Z`.
- [x] 5. E7 on dev: threshold sweep on `E7-dev-20261203T185734Z` →
  0.5; reviewed-code run `E7-dev-20261203T192239Z`: equal to E6 on every
  metric; vs E5 fine acc. +0.01 [−0.02, +0.05], citation P −0.04 [−0.08,
  −0.01]; group E refusal 12/12 (7 out_of_scope, 3 low_score, 2 model);
  1 retry, 0 low confidence; latency p50 3.3 s, p95 4.8 s (rerank scores
  cached from M4, so live latency is higher). Codex tests on
  `test/m5-e6e7` (9) and `test/m5-citlist` (6).
- [x] 6. Test runs done, once each (user OK #3): `E6-test-20261204T012851Z`,
  `E7-test-20261204T013249Z`, paired vs B1, E5 and E6. E7 test: fine acc.
  0.93 (= E5 and E6), citation P 0.80 (vs E5 −0.09 [−0.16, −0.02], same
  extra-Point effect as dev), Recall@10 1.00, MRR 0.91, temporal P 0.90,
  refusal P/R 1.00/1.00 (group E 6/6); E7 vs E6: no metric moves outside
  ±0.02 except refusal_correct C +0.11 [0.00, 0.33]. Latency p50 3.1 s,
  p95 4.5 s (cached rerank scores). README: tables regenerated from the
  rescored summaries (B0–E7) and the paired files, which were stale for
  E1–E5 (e.g. E4 vs E3 citation P −0.09 → −0.05) and are regenerated; E6/E7
  notes, spot-check precision. After the extractor fix, E7 rerun on dev
  only (user OK): `E7-dev-20261204T020357Z` vs `E7-dev-20261203T192239Z`
  fine acc. +0.01 [0.00, +0.04], citation P −0.01 [−0.03, 0.00].
- [x] 7. API `/api/ask`, `/api/health` (ccacecf); Codex tests
  `test/m5-api` (16, pass); Codex security review: 0 high, 4 medium,
  5 low; fixed in 68b74a1 (regression tests `test/m5-secfix`, 5, pass).
  End-to-end against Azure (2026-12-04, 0ad00b9, `uv run --group embed
  --env-file .env uvicorn luatgt.api.main:app --port 8765`):
  - `GET /api/health` → `{"status":"ok"}`.
  - `POST /api/ask {"question":"Xe máy vượt đèn đỏ bị phạt bao nhiêu
    tiền?","as_of":"2024-06-01"}` → 200 in 27 s: "… phạt tiền từ 800.000
    đồng đến 1.000.000 đồng theo khoản 5 Điều 47 Nghị định 100/2019/NĐ-CP",
    `as_of_used` 2024-06-01, intent `fine_lookup`, confidence `high`, one
    citation `100/2019/NĐ-CP#D47.K5`, `trace_id` a UUID. **Wrong
    citation**: D47.K5 is red light at a railway crossing ("khi đèn đỏ đã
    bật sáng"); the right one is D6.K4.e ("Không chấp hành hiệu lệnh của
    đèn tín hiệu giao thông"), same amount. Verification cannot see it
    (cited provision in context, amounts in its text); no benchmark
    question uses "vượt đèn đỏ" for a road signal. Follow-up below.
  - `POST /api/ask` "Đi xe máy không đội mũ bảo hiểm bị phạt bao nhiêu?",
    `as_of` null → 200 in 109 s (live CPU reranking): 400.000–600.000
    đồng, `168/2024/NĐ-CP#D7.K2.h`, `as_of_used` 2026-12-04, `structured`
    holds that record. Correct.
  - `POST /api/ask` "Thủ tục ly hôn đơn phương cần giấy tờ gì?" → 200 in
    1.5 s: refusal text, intent `out_of_scope`, no citations, `structured`
    null. Correct.
- [x] 8. Result drafted; Codex branch review (3 high, 9 medium, 2 low):
  fixed 4, 7 (points), 12, 13, 14 with regressions
  (`tests/test_m5_branch_review_fixes.py`, 8); the rest parked (Decisions,
  Needs your input #7). 609 tests green. PR #22 merged, tag `m5`.

Risk tier: High (reported numbers, authority behavior, user input to an
external API) → tests first for each step's acceptance, independent
review per step, cross-model branch review before the PR. Solo mode: the
second model (Codex Test-author/Reviewer) runs only when the user starts
it; suggest `/tientien-mode team` for steps 2 and 5.

## Decisions

- 2026-12-04 (auto): E6 builds on E5 (cumulative ablation, §11.3), so the
  E6 row is paired against E5 as well as B1.
- 2026-12-04 (auto): `as_of` keeps the M4 rule parser (measured: temporal
  P 0.90–0.91); the LLM query understanding does not override it.
- 2026-12-04 (auto): the citation format stays the natural Vietnamese form
  the M3/M4 prompt uses (parsed into provision ids); §7.2's
  "[provision_id]" is satisfied by parsing, so stored runs stay comparable.
- 2026-12-04 (auto): E6 design (a) vs (b) is settled by a dev experiment,
  not by asking.
- 2026-12-04 (user): #1 (a) JSON/JSONL files in M5; Postgres in M6.
- 2026-12-04 (user): #2 (a) query understanding reuses the generation
  deployment.
- 2026-12-04 (user): #4 (a) API is `/api/ask` (non-streaming) +
  `/api/health`; the rest of §9 in M6.
- 2026-12-04 (user): team mode for M5 (roles from the profile).
- 2026-12-04 (auto): step 1 puts the parsers in `generation/citations.py`
  and `generation/numbers.py` (not `verify.py`): they are parsers both
  verify and the metrics use; `verify.py` arrives with step 5.
- 2026-12-04 (auto): step 1 had no independent review: a move with no
  logic change, locked by the unchanged E1–E5 prompt-context tests
  (533 passed before and after).
- 2026-12-04 (auto): extraction covers 46/2016, 100/2019 and 168/2024 (every
  consolidated decree with "Xử phạt" Articles), not only 100 and 168: group
  C asks about 2016–2019 too. Rail Articles (46/2016 Art. 40+, 100/2019
  Art. 39–73) are dropped (SPEC §1.4).
- 2026-12-04 (auto, review fix): a suspension or points provision with a
  condition ("gây tai nạn", "trường hợp", "tái phạm") or several ranges
  goes to manual review, never to a record; conditional confiscation stays
  verbatim in `other_penalties`. Codex finding 7 (supplement for a Point
  that is itself an accident behavior) kept as manual review: missing,
  not wrong.
- 2026-12-04 (auto, review fix): `Violation` gains `org_fine_min/max`
  (superset of §5.3) for leads "đối với cá nhân, từ … đối với tổ chức";
  `fine_min/max` stay the individual's range.
- 2026-12-04 (auto, review fix): `vehicle_type` only for Articles titled
  "Xử phạt [, trừ điểm …] người điều khiển / người đi bộ"; other Articles
  get None (= any road user).
- 2026-12-04 (auto): E6 variant (b) looks records up by BM25 over
  `behavior_text` with the rewritten query, filtered by vehicle type and
  period, instead of LLM `behavior_tags` (§7.2 names "behavior_keywords"
  as the query side; tags would cost an LLM pass over 2,268 records). Tags
  only if (b) wins and needs them.
- 2026-12-04 (auto): E7 verification evidence = the context passages plus
  the records' behavior texts; record numbers count as supported.
- 2026-12-04 (auto): citation parser reads coordinated units ("điểm b
  khoản 9 và điểm b khoản 12 Điều 7 …") — a metric bug since M3; every
  stored run rescored (ca131c3), so README rows B0–E5 must be refreshed.
- 2026-12-04 (auto): E6 lookup (a) (context records): tie with (b) on dev,
  (a) is smaller (plan tie rule); §7.2 2a wording ("lookup by vehicle_type")
  differs — SPEC edit to propose with the PR.
- 2026-12-04 (auto): refusal threshold 0.5: on dev it refuses no A–D
  question (lowest A–D top score 0.661) and backs up the model on the
  three low-score traps (0.155–0.491).
- 2026-12-04 (auto, security review): M4 (unreadable query-understanding
  reply → in scope) kept: the Codex step 3 test locks it, refusal still has
  the threshold and the model; L2 (date check before the understanding
  call) kept: the E7 test locks the call order; one cheap call — cost
  control is M6. Rate limit, auth, CORS: M6.
- 2026-12-04 (auto, branch review): fixed in the API: a cited id outside
  the corpus gets no source card (4), `/api/health` is async (12), `as_of`
  must be exactly YYYY-MM-DD (13), an empty answer deployment fails before
  model loading (14); extraction: conflicting points for one behavior go to
  manual review (7; its tractor-suspension case has no instance in the
  corpus, checked). Parked, because each changes the measured E7 or needs
  design: 1 (retrieve with the rewritten query too), 2–3 (verification
  needs a citation per substantive answer and checks each number against
  its own citation), 5 (future-dated provision for a month question), 6
  (records/corpus provenance check at startup), 8 (E7 CLI default
  threshold; README documents `--refuse-below 0.5`), 9 (raw `[id]`
  citations unscored; the prompt asks for the natural form), 10 (scorer
  version in `compare.py`; stale paired files were regenerated by hand),
  11 (test guard race; one operator).
- 2026-12-04 (auto, spot-check fixes): an additional-penalty text is read
  per sentence (a "gây tai nạn" sentence no longer holds back the
  unconditional one before it); a parenthesized condition holds back only
  its own "; " reference group; points "(khi điều khiển xe ô tô)" count only
  when that vehicle is the Article's; a record ends where a source text is
  amended. Records 2,268 → 2,295 (splits); 64 suspensions and 16 points
  filled; no existing value changed. Independent review: 1 high (a later
  sentence with no reference of its own dropped silently → now manual
  review), 3 low fixed, 1 low kept (only the first qualified points phrase
  is read: missing, not wrong; one such text in the corpus). E6/E7 dev and
  test runs used the pre-fix records (`violations_sha256 6e02…`).
- 2026-12-04 (auto): `E7-test-20261204T013249Z` records `dirty: true` only
  because the E6 test report folder was still untracked; code was e0ba65d
  unchanged (E6 test run: `dirty: false`).
- 2026-12-04 (auto): refusal threshold sweep reads `top_score` from one E7
  dev run without a threshold (`results.jsonl` `info`), then one E7 dev
  run with the chosen threshold confirms it.

## Needs your input

- [x] 2026-12-04 — **#7 Parked branch-review findings 1–3.** User chose (a): ship as measured; 1–3 first in M6. Codex found
  that E7 asks the model for a legal rewrite of the question but retrieves
  with the original wording (finding 1: likely cause of the "vượt đèn
  đỏ" → railway citation), and that verification accepts an answer with
  no citation or with a number backed by a different cited provision
  (2–3). Options: (a) ship M5 as measured, and do 1–3 first in M6 with
  new dev runs (test once again next milestone); (b) fix now, rerun E7 on
  dev, and report test as measured before the fix. Recommend (a): the
  test numbers stay those of the code that produced them, and 1 changes
  retrieval, which needs its own ablation row. Blocks: the PR.

- [x] 2026-12-04 — **#6 Merge the Codex test branches.** Done (user OK):
  six squash commits d3744ed..e0ba65d, 593 tests green. Five branches of
  acceptance and regression tests written by Codex, all passing on this
  branch (588 + 5 tests with them): `test/m5-step2` (12, extraction),
  `test/m5-steps3-5` (12, query understanding + verify), `test/m5-e6e7`
  (9, E6/E7), `test/m5-citlist` (6, citation lists), `test/m5-api` (16)
  and `test/m5-secfix` (5). Merging needs your OK (ADR 0001 / agents.md).
  Recommend: merge all (squash each). Blocks: the PR (without them the
  branch keeps no test for M5 code).

Answered 2026-12-04 (user: "duyệt plan, làm theo đề xuất của bạn"); see
Decisions. #3 had no recommendation, so it is asked again at step 6.

- [x] 2026-12-04 — **#1 Where violation records and chunks live in M5.**
  SPEC §6 says Postgres + pgvector. Today everything is JSON files loaded
  into memory (a few thousand chunks), and that is what E1–E5 measured.
  Options: (a) JSON/JSONL files in M5, Postgres with Docker Compose in M6
  — M5 numbers stay comparable with M4, less setup now; (b) Postgres now
  — closer to the final system, but adds a DB, migrations and Docker to
  this milestone and a risk that retrieval numbers move.
  Recommend (a): M5 is about answer quality; the DB changes storage, not
  answers. Blocks: steps 2 and 7 storage format (code goes behind a small
  loader either way).
- [x] 2026-12-04 — **#2 Chat model for query understanding.** SPEC §8.1
  wants a small, cheap model for it. Options: (a) reuse the generation
  deployment now, compare a small one later; (b) you create a small
  deployment (e.g. a mini model) in Azure and give its name in `.env`.
  Recommend (a): one fewer variable while measuring E6; cost is small at
  eval scale. Blocks: nothing (step 3 reads the deployment name from env).
- [x] 2026-12-04 — **#3 Test split runs.** User OK; run once each. One test run each for E6 and
  E7 at step 6 (§11.4 allows at most one per milestone). OK in advance,
  or ask at step 6? Blocks: step 6 test half.
- [x] 2026-12-04 — **#4 API scope.** Roadmap M5 only names `/api/ask`.
  Options: (a) `/api/ask` (non-streaming) + `/api/health`; the rest of §9
  in M6 with the SPA; (b) all of §9 now. Recommend (a): `/feedback` needs
  the DB, `/history` and `/violations` have no user before the SPA.
  Blocks: step 7.

- [ ] 2026-12-04 — **#5 Spot-check of violation records.** User chose the
  recommendation. Codex pre-check
  (`data/reports/spot_check_violations_2026-12-04_precheck.yaml`): 26
  match, 4 mismatch (#11, 14, 19, 21). User grades those 4 plus 10 random
  matches (seed 20261204): #1, 3, 4, 6, 7, 13, 18, 20, 25, 28. Proposed:
  an omitted unconditional suspension counts as `wrong`. User graded
  (`..._reviewed.yaml`): 9 ok, 5 wrong (#11, 13, 14, 19, 21; #13 was a
  Codex "match"). Spot-check precision 25/30 = 83.3% (Wilson 66.4–92.7%);
  human-graded 9/14 = 64.3% (38.8–83.7%). #11 was already fixed in 7c5b4cf
  (the sheet predates it); #13, 14, 19, 21 fixed in c5bb0dc (new `violations.jsonl`). 30 random
  records (seed 20261204) in
  `data/reports/spot_check_violations_2026-12-04.yaml`, each with its
  source texts. Codex pre-checks them (as in M2, where the agent
  pre-checked and you reviewed mismatches plus 10 random ones); you then
  mark `verdict` on the flagged ones and 10 others. This gives the
  "spot-check precision" number for the README. Blocks: nothing until the
  Result section.

## Validation

- Focused proof: extraction fixture tests per clause form; verify() unit
  tests (fake citations, wrong numbers, regenerate path); refusal paths;
  API TestClient tests (shape, validation errors, refusal has no
  citations).
- Integration or end-to-end proof: E6/E7 dev and test runs with paired CIs
  vs B1 and the previous config; one real `/api/ask` call pasted here.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Done when (roadmap §13 M5) met: Fine Accuracy measured for E6–E7 on dev
and once on test, and `/api/ask` answers end to end (step 7).

- Test (62): E7 fine accuracy 0.93 [0.85, 1.00] (= E5, E6), citation P
  0.80 (vs E5 −0.09 [−0.16, −0.02]), citation R 0.92, Recall@10 1.00, MRR
  0.91, temporal P 0.90, refusal P/R 1.00/1.00 (E5 0.86/1.00). README
  tables regenerated for B0–E7 after the list-aware citation rescore.
- Violation records: 2,295 from 46/2016, 100/2019, 168/2024; fine coverage
  1.0 of road penalty leaves; 43 provisions in manual review; spot-check
  precision 83.3% (25/30, 66.4–92.7%) before the four extractor fixes.
- API: `POST /api/ask` (§9 shape, non-streaming), `GET /api/health`;
  security review fixed. Live latency on CPU 27–109 s per answered
  question (reranker); eval latency 3–5 s with cached rerank scores.

Limitations:

- Structured records do not raise fine accuracy (already 0.93 at E5) and
  cost citation precision: answers cite the additional-penalty Points gold
  does not list. Measured, not fixed.
- Verification checks that citations are in context and numbers occur in
  them; it cannot catch a plausible wrong provision with the same amount
  (step 7: "vượt đèn đỏ" → railway crossing D47.K5).
- E6/E7 test runs used the records before the spot-check fixes (dev rerun:
  no change beyond ±0.01).
- Group C stays weak (fine accuracy 0.67, temporal P 0.32, n = 9).
- §7.2 2a says lookup by `vehicle_type`; E6 attaches the records of the
  context provisions instead (tie on dev, smaller). SPEC edit proposed with
  the PR, not made.

Follow-up (M6+): ONNX int8 reranker or GPU (latency); colloquial
behavior terms ("vượt đèn đỏ", "kẹp ba") in query rewriting and a
benchmark slice for them; gold that lists additional-penalty Points, or a
citation metric that accepts them; Postgres, `/api/feedback`, streaming,
Langfuse, rate limit/auth (plan Out of scope).
