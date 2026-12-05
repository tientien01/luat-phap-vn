# Execution Plan: M6a Backend (M5 fixes, ONNX int8, Postgres, full API)

Date: 2026-12-04

## Status

Completed 2026-12-05 (PR #24, squash commit `0b116ae`; no tag: `m6`
follows M6b)

## Outcome

The backend half of SPEC §13 M6, ready for M6b (React SPA + Azure deploy):

- M5's parked branch-review findings 1–3 fixed and measured on dev.
- Embedder and reranker served as ONNX int8, fp32 vs int8 measured on dev.
- `docker compose up` serves the API from Postgres + pgvector.
- The rest of §9: `/api/feedback`, `/api/provisions/{id}/history`,
  `/api/violations`, SSE streaming; per-IP rate limit, CORS, Langfuse
  tracing.
- One test-split run of the final configuration; README rows.

M6's "Done when" (public URL, budget alerts, cold start) is M6b's.

## Context

- Roadmap: `docs/roadmap.md` §13 (M6), risks §14.
- Pipeline and API: `docs/architecture/overview.md` §7.2–7.3,
  `docs/product/api-ui.md` §9, `docs/architecture/data-model.md` §6.
- Stack, Docker, uv groups: `docs/architecture/stack-deployment.md` §8.
- Evaluation: `docs/product/evaluation.md` §11 (paired bootstrap vs B1).
- M5 plan: `docs/plans/completed/m5-structured-verify-api.md` (Decisions,
  Needs your input #7, Result → Follow-up).
- Code: `src/luatgt/generation/generate.py` (`Pipeline.answer`),
  `src/luatgt/generation/verify.py`, `src/luatgt/retrieval/`,
  `src/luatgt/api/`, `eval/run_eval.py`.

## Scope

In scope: the Outcome list.

Out of scope (M6b): React SPA, Bicep, GitHub Actions, Static Web Apps,
Azure deploy, budget alerts, cold-start measurement. M7: full eval set.

## Approach

1. **M5 findings 1–3.**
   - Finding 1: `Pipeline.retrieve_with` ∈ {`question` (default, E1–E7
     unchanged), `rewritten`, `both`}. `rewritten`: candidates come from
     `Query.rewritten_query`; `both`: RRF of the candidate lists of the
     question and the rewritten query, cut to `K_CANDIDATES`. Rerank
     always scores against the user's question. No query understanding, or
     a rewrite equal to the question → same as `question`. Design fork
     settled on dev (higher fine accuracy, then Recall@10; tie → the
     smaller, `rewritten`); the winner becomes config E8 = E7 + it.
   - Finding 2: a substantive answer (not empty, not the refusal) with no
     parsed citation fails verification.
   - Finding 3: each amount is checked against the citations of its own
     sentence; a sentence citing nothing falls back to all the answer's
     citations (today's rule).
   - Proof: Codex Test-author tests first (`test/m6a-step1`), then build,
     done command, E7 dev rerun (2–3 change E7) and E8 dev runs, paired vs
     `E7-dev-20261204T020357Z` and B1.
2. **ONNX int8** embedder and reranker (export + quantize in the `ingest`
   group, runtime `onnxruntime`); corpus embeddings recomputed with the
   same model (§8.1). fp32 vs int8 on dev: Recall@10, MRR, fine accuracy,
   live latency p50/p95.
3. **Postgres + pgvector + Docker Compose** (§6, §8.1): schema, loader from
   the processed JSON/JSONL, retrieval reads from the DB. Proof: dev
   rankings identical to step 2's for every question. Multi-stage
   Dockerfile per §8.6.
4. **Rest of §9**: feedback (DB), provision history, violations lookup,
   SSE (`stream: true`), per-IP rate limit, CORS from config, Langfuse
   tracing (no-op without keys). Security review (user input, external
   calls, secrets).
5. **Test split once** for the final config, README tables, Codex branch
   review, PR (user OK).

## Risks And Recovery

- Steps 1–2 move reported numbers: every change is a new config or a
  measured paired difference; earlier rows stay as measured.
- int8 hurts retrieval (§14): keep fp32 as an option; report both.
- Postgres changes rankings by accident: step 3 requires identical rankings
  on dev before anything else changes.
- Recovery: each step is one commit on `feat/m6a-backend`; revert it.

## Progress

- [x] 0. Branch `feat/m6a-backend`, plan saved (Gate 1: user 2026-12-04).
- [x] 1. M5 findings 1–3 (abca45e). Codex tests on `test/m6a-step1` (e617d6c,
  25 tests: 18 fail on 4b11391, 25 pass on 3a135b1; merge waits for the
  user). Built 3a135b1 (`retrieve_with`, E8, per-sentence amounts,
  citation required); done command green (609 + tt-doctor). Tests merged
  (user OK, e736c75). Codex review: 3 high, 3 medium, all verified and
  fixed (see Decisions); regression tests on `test/m6a-step1-fixes`.
  First dev runs stopped before any report (fixes change E7/E8).
  Regression tests merged (user OK, f1ddfd7). Dev runs (117 samples):
  `E7-dev-20261204T052702Z` vs `E7-dev-20261204T020357Z`: every metric
  0.00 (fine acc. 0.976, citation P −0.00 [−0.02, +0.01]), retries 2 vs 1.
  `E8-dev-20261204T053404Z` (rewritten) vs new E7: all 0.00 though top-10
  differs on 67/117 (Recall@10 1.00 and MRR 0.96 at ceiling; dev has no
  colloquial-behavior question, M5 note). `E8-dev-20261204T060139Z`
  (both) vs new E7: fine acc. 0.00, Recall@10/MRR 0.00, citation P +0.02
  [0.01, 0.04]; vs B1: fine acc. +0.65 [0.54, 0.75]. Picked `both`; API
  switched to E8. Pending: Codex fix of the E8 default regression test.
- [x] 1b. Vehicle-type filter (user OK 2026-12-04). Live check after step
  1 (API on E8, one example, not a measurement): "Xe máy vượt đèn đỏ bị
  phạt bao nhiêu tiền?" → as_of 2024-06-01 cites `100/2019/NĐ-CP#D47.K5`
  (railway crossing; right: `D6.K4.e`), as_of today cites
  `168/2024/NĐ-CP#D8.K7.c` (Article 8 = special-use machinery, 6–8 M;
  right: `D7.K7.c`), 21 s each. Cause: "xe máy" matches "xe máy chuyên
  dùng"; query understanding finds `motorbike` but retrieval ignores it.
  Fix (SPEC §7.2 2a "by vehicle_type"): `Pipeline.vehicle_filter` keeps
  candidates whose Article's vehicle (from the violation records) is the
  understood vehicle or none; no understood vehicle → no filter. Config
  E9 = E8 + it. Proof: Codex tests first; dev no-regression vs
  `E8-dev-20261204T060139Z`; a live probe list (5–10 questions, gold you
  review) as evidence only; real measurement with the M7 colloquial slice.
  Codex tests on `test/m6a-step1b` (12685e7, merged d898568); built
  9b9e7b5; done command green. `E9-dev-20261204T062647Z` vs E8: fine
  acc., citation recall, Recall@10 0.00 on every slice; MRR +0.02 [0.00,
  0.05]; citation P −0.03 [−0.05, −0.00]; temporal P −0.01 [−0.01,
  −0.00] (C −0.05). Per-question check (17 changed): both drops are
  scoring artifacts, answers not worse (see Decisions). Probes
  (`probes-20261204T065929Z.json`, 10 questions): E8 7/10, E9 8/10 (P07
  fixed); P01 still cites the railway crossing (2024), P02 now cites the
  right Article 7 but the wrong clause (K4.c, right: K7.c).
  Codex review: 3 medium, 3 low. Fixed (user OK): empty candidates →
  `low_score` refusal without an answer call; E6–E9 reject an empty
  violations file; API serves E9; probes require the gold passage in
  context and no verification problem. Regression tests on
  `test/m6a-step1b-fixes` (4bbbb73: 6 fail at db9469c, merged 8974ea1);
  fix f132286; done command green (686 + tt-doctor). Parked: findings 1
  (Article → vehicle ignores validity) and 2 (a title naming several
  vehicles keeps the first); neither occurs today (47 Articles, one
  vehicle each), both matter when the corpus grows.
  Probe rerun with the stricter check (`probes-20261204T132412Z.json`):
  E8 7/10, E9 8/10, same as before. P01 and P02 fail in retrieval (gold
  not in context): the law says "không chấp hành hiệu lệnh của đèn tín
  hiệu giao thông", not "vượt đèn đỏ", so P01 matches the railway-crossing
  clause (`100/2019#D47.K5`: "vượt đường ngang… khi đèn đỏ đã bật sáng")
  and E9's P02 the overtaking clause (`168/2024#D7.K4.c`). Vehicle
  filtering is done; the colloquial-meaning gap is M7's slice (untested
  guess: rerank scores the user's wording, not the rewrite).
- [x] 2. ONNX int8. Codex tests (`test/m6a-step2`, 1c5e8ac: 12 fail at
  7354b85, merged 1187e25). Built 75a37b2: `models/export_onnx.py`
  (torch.onnx + onnxruntime dynamic int8; `optimum-onnx` conflicts with
  sentence-transformers), `OnnxEmbedder`/`OnnxReranker` (onnxruntime +
  tokenizers only), `run_eval --onnx fp32|int8`. Export check vs torch
  (3 texts): fp32 cosine 1.0000, reranker |Δ| 0.0000; int8 cosine ≥ 0.984,
  reranker |Δ| ≤ 0.104. Sizes 2,179/2,183 MiB fp32 → 559/560 MiB int8.
  Found: int8 vectors moved up to 0.027 with batch-mates' padding (fp32
  0); fixed with one item per call (f1a3a4f; 160 chunks 39.6 s vs 51.1 s
  at batch 16), tests made batch-agnostic by Codex (merged b44e2d6).
  `E9-dev-20261204T144254Z` (int8) vs `E9-dev-20261204T062647Z` (torch):
  fine acc. −0.01 [−0.04, 0.00], citation P −0.01 [−0.04, +0.01],
  Recall@10 0.00, MRR −0.00 [−0.01, 0.00], refusals 10 vs 10; top-10
  identical on 7/117 only; one answer flips (B045 cites `D6.K7.b`).
  `eval/bench_models.py` (30 dev questions: encode + rerank 20 chunks,
  `bench-models-20261204.jsonl`): peak RAM torch 5,275 MiB, ONNX fp32
  3,296, int8 2,066; load 22.0 / 5.3 / 3.8 s; p50 torch 40.2→27.5 s,
  fp32 10.2→12.1 s, int8 5.6→13.7 s across two runs (laptop noise; order
  not stable, latency to be measured on Azure in M6b).
  Reviews: `ecc:rag-pipeline-reviewer` approve with conditions (parity on
  3 texts only; dev at ceiling; refusal threshold); Codex 7 medium/low, no
  high. Checked on existing runs: top-1 retrieved agrees 107/110, mean
  top-10 overlap 0.87, top rerank score int8−torch mean −0.002 (max
  0.096), 0 answer/refuse flips at 0.5 (`dirty` was only friction.md).
  Corpus parity: int8 vs torch on all 5,266 chunks cosine min 0.970 (p50
  0.979); fp32 vs torch on the 50 longest (≤ 966 tokens) + 200 random
  1.00000; reranker on 20 dev questions × 35 chunks (5 longest incl.):
  fp32 |Δ| 0.00000 (long pairs too), int8 max 0.132, p95 0.048, Spearman
  mean 0.963 (min 0.903), candidate top-1 14/20, 0 threshold crossings.
  Fixed (1a5b8ef, Codex regressions merged 338187c): staged and checked
  exports, no overwrite without --force, capped token counts raise,
  `--onnx` rejected for B0/B1, bench memory API. Not applicable: GPU vs
  CPU (torch here is the CPU build). Parked: an artifact fingerprint in
  the ONNX cache keys (needs a name-contract change; `--force` +
  clearing caches guards it today).
  API serves ONNX int8 (user (a); Codex tests merged aaf017c; 70f5b32).
  Done command green (714 + tt-doctor). Live probes on the int8 API
  (`probes-20261204T170559Z.json`): E9 8/10, same citations as torch.
  A parity run that loaded six models at once peaked at 11.8 GB and grew
  the C: page file until C: had ~0.5 GB free; heavy checks now run one
  model per process.
- [x] 3. Postgres + pgvector + Docker Compose. Codex tests on
  `test/m6a-step3` (d5617e2: 7 fail at e36b680; 8 pass on the build with
  Postgres; merge waits for the user). Built `luatgt.db` (schema, loader
  `python -m luatgt.db.load`, read-back, `PgDense`), API reads the DB when
  `DATABASE_URL` is set (file path unchanged otherwise), SPEC §6 updated.
  Done command green (714 + tt-doctor). Parity on the real corpus
  (`dbparity.py`): chunks, corpus ids, violations, graph equal to the
  files; dense top-30 (all, as_of-filtered) and top-100 identical on all
  351 dev lists (117 × 3). Load: 12 documents, 8,974 provisions, 9,975
  versions, 1,976 references, 2,295 violations, 5,266 chunks.
  Dockerfile (2.82 GB image: runtime group + int8 models) and compose
  built; `docker compose up` + `/api/ask` not yet proven: Docker Desktop
  stopped while C: fell to 3.1 GB free. Pending: that proof,
  `ecc:rag-pipeline-reviewer` + Codex review.
  Reviews: `ecc:rag-pipeline-reviewer` (no ranking defect; medium:
  empty DB starts, pool never closed) and Codex (high: a DB reload under
  a running API shifts `ord` positions; an empty corpus folder truncates
  the served corpus; medium: lock waits, fresh-volume startup). Fixed in
  8ccf792 (results by chunk id, `ValueError` before any write on an empty
  corpus, `check_embedder` on empty/missing tables, pool closed, 15 s
  statement timeout); regression tests in the step 4 card (10–12).
  Not fixed (low): `context_header` lacks the parent clause fine (no
  reader yet); duplicate `allowed` positions (the pipeline never sends
  them). Docker: the first image layer was corrupted when C: filled
  (empty `tokenizer.json`, container exit 135); the rebuild was stopped at
  0.3 GB free on C:; Docker Desktop then lost its host port forwarding.
- [x] 4. Rest of §9. Codex tests on `test/m6a-step4` (e1b9160: 19 fail at 78c4a55;
  on 8ccf792 20 pass, 6 [DB] skipped: Docker lost its host ports; merge
  waits for the user; the Lead fixed the DB env name its card had
  garbled). Built
  8ccf792: SSE (`token`/`retry`/`done`/`error`), history, violations,
  feedback (503 without a DB), per-IP limit 10/min + 100/day (429 +
  Retry-After; last X-Forwarded-For hop only with
  `LUATGT_TRUSTED_PROXY=1`), CORS from `LUATGT_CORS_ORIGINS`, Langfuse
  tracer (no-op without keys, never fails a request). Done command green
  (715 + 6 DB-skipped + tt-doctor). An M5 test that rejected
  `stream: true` lost that case (now accepted).
  Docker fixed by the user (disk image moved to D:, restart): the step 3
  and 4 [DB] tests pass (34/34 after 45aa972: `PgDense` chunks optional,
  violations must name corpus provisions). Rebuilt image; `docker
  compose up`: health in ~15 s, 1.83 GiB RAM; `/api/ask` (helmet,
  2025-06-01) 200 in 13.8 s, high, cites `168/2024/NĐ-CP#D7.K2.h`; SSE 56
  tokens + `done` in 12.9 s (one example each, not a measurement).
  Codex review + security: high (several X-Forwarded-For fields; SSE
  keeps working after a disconnect), medium (limiter pruning, CORS `*`,
  same-id reload, body read before the limit, Langfuse gets the
  question), low (history race, NUL → 500). Fixed: last field's last
  hop, SSE stops at the next token after a disconnect, daily pruning
  keeping live minutes, `*` rejected, NUL → 422, history in one query,
  loader says to restart the API. Kept: Langfuse input (SPEC §8.1, only
  with keys); body before the limit (Azure ingress caps bodies).
  Regression tests `test/m6a-step4-fixes` (bf05146: 4 fail at 45aa972, 5
  pass after; merge waits for the user).
- [x] 5. Test split, README, branch review, PR #24 (merged by the user
  2026-12-05 as `0b116ae`). Langfuse proven
  (user keys, region `jp` via `LANGFUSE_BASE_URL`, fixed in 9ecd2d0): the
  `ask` observation of trace `49602e11…` is on Langfuse. Test split, once
  (user OK): `E9-test-20261204T183355Z` (int8, refuse 0.5, current
  2026-12-02, 62 questions, 0 empty, 121 chat calls). vs B1: fine acc.
  +0.54 [+0.39, +0.72], citation P +0.58 [+0.44, +0.71]. vs E7: every
  interval holds 0 (fine acc. −0.02 [−0.11, +0.07], citation P +0.00,
  MRR +0.01, temporal P +0.01); C 0.89 vs 0.67, colloquial MRR +0.19
  [0.00, +0.38]. Changed questions: C008, C015, D009 gain; A047, B022
  lose to the vehicle filter ("xe bánh xích" understood as tractor, its
  Article filed under cars); A045, B048 lose at generation (gold
  retrieved). README updated (E9 rows, int8, API section).
  Branch review (Codex + `ecc:python-reviewer`): no Codex high; Claude
  high: no LLM timeout and unbounded concurrent asks. Fixed: client
  timeout 60 s / 1 retry; `LUATGT_MAX_CONCURRENT_ASKS` (4, 503 +
  Retry-After, a 503 costs no quota, SSE holds its slot); settings ≥ 1;
  history/violations/feedback limited to 60/min per IP; CORS exposes
  Retry-After; feedback sent to Langfuse as a `user_feedback` score
  (US-07 AC1); no start or load with empty violation records; `E()`
  defaults to `both`; the SDK stream is closed early and a content-filter
  cut raises; pool 8 and closed on a failed start; README claims fixed
  (E8 dev citation P, C range, ONNX export step). Kept (low): usage
  counters not atomic (unread by the API), limiter memory within a day,
  `Any` types from `app.state`, startup reads not in one snapshot.
  Regression tests `test/m6a-branch-fixes` (59b664c: 20 fail at 805f020,
  20 pass after; merge waits for the user).
  Live: a feedback POST lands in Postgres and as a `user_feedback` score
  with its comment on the Langfuse trace (US-07 AC1). Round 2 (Codex,
  fix diff only): high, an SSE ask whose body never runs kept its slot;
  medium, a failure while preparing an ask kept its slot, and the pool
  stayed open on empty records. Fixed: `_Slot` released exactly once on
  every path (worker end, never-started body via `weakref.finalize`,
  thread start failure, preparation failure); records checked inside the
  pool guard. Regression tests `test/m6a-slot-fixes` (890cbf3: 5 fail at
  5f80533, 5 pass after; merge waits for the user). Review loop closed
  (two rounds).

Risk tier: High (reported numbers, user input to external APIs, secrets).
Team mode: Codex Test-author before each behavior step, Codex Reviewer per
step, Codex branch review before the PR; `ecc:rag-pipeline-reviewer` on
steps 1–3 (profile route).

## Decisions

- 2026-12-04 (user): split M6 into M6a (this plan) and M6b (SPA + Azure),
  one branch and one PR each; team mode.
- 2026-12-04 (user, M5 #7): findings 1–3 first in M6, with new dev runs.
- 2026-12-04 (user): colloquial-behavior slice (20–30 questions with
  "vượt đèn đỏ", "kẹp ba", "lạng lách"…, gold reviewed by the user) goes
  into M7's eval-set growth; it is what can measure E8's finding-1 gain.
  M6a reports E8 as measured on dev/test without it.
- 2026-12-04 (auto): no tag for M6a; tag `m6` after M6b meets M6's
  "Done when" (decision 0001 tags milestones; M6 is one milestone).
- 2026-12-04 (auto, step 1 review): (1) refusal wording no longer skips
  the amount check (was so since M5), only the citation requirement; (2) a
  record's fine is backed only by its own provision, its suspension and
  points also by its sources; (3–5) sentences end at [.!?] (closing
  markdown allowed, not after "TP."/"Q."…), a blank line, a list item, or a
  line break after a citation, so wrapped amounts and citation lists stay
  whole; (6) `--retrieve-with` other than `E8_RETRIEVE_WITH` is dev only.
  Kept: a passage holding several provisions backs all its amounts for any
  of them (point chunks make this rare).
- 2026-12-04 (auto): E8 = `both`, not the tie rule's `rewritten`: fine
  accuracy and Recall@10 tie (ceiling), but `both` raises citation
  precision (+0.02 [0.01, 0.04] vs E7 and vs `rewritten`), a §1.5 target
  metric, and keeps the question's own candidates. Dev cannot show the
  finding-1 benefit; see Needs your input (colloquial slice).
- 2026-12-04 (user): E9 meets "dev no-regression". Its citation
  precision drop comes from extra citations of supplementary-penalty
  clauses (points, suspension, confiscation; e.g. `100/2019#D5.K11.b` is
  the suspension source of `D5.K2.đ`), which gold omits; its temporal
  precision drop is on C (period) questions, where the filter swaps
  wrong-vehicle in-force passages for right-vehicle expired ones, and the
  metric scores one `as_of`. Metrics stay unchanged in M6a; M7 adds
  supplementary-penalty sources to gold and a period-aware temporal
  precision for C.
- 2026-12-04 (auto, step 2): no ONNX fp32 dev run: it matches torch
  (cosine 1.0000, reranker |Δ| 0.0000), so the torch E9 run is the fp32
  baseline; saves one Azure dev run.
- 2026-12-04 (auto, step 2): ONNX models run one item per call: int8
  dynamic quantization made results depend on batch-mates (measured).
- 2026-12-04 (auto): the finding-1 winner is named E8; SPEC §11.3 gains
  the row only with the user's OK (Needs your input).
- 2026-12-05 (user): step 3 stores retrieval chunks in a new `chunks`
  table (id, ord, text, document_id, provision_ids, validity, embedding
  vector(1024)); `provision_versions.embedding` is dropped; SPEC §6 is
  updated in the PR. `references_` gains the referencing version's
  validity (load_graph needs it).
- 2026-12-05 (user): dense search runs in pgvector, exact (no HNSW on the
  filtered query), ordered by inner product then chunk order; dev parity
  vs step 2 is measured and reported.
- 2026-12-05 (user): SSE streams tokens; a failed verification emits
  `retry` and streams the rewrite; the last event `done` carries the full
  `/api/ask` JSON.
- 2026-12-05 (user): per-IP limit on `/api/ask`: 10/minute and 100/day by
  default (env-configurable), in memory (one replica).
- 2026-12-05 (user): §11.3 gains E8 and E9; E9 is the full system.
- 2026-12-05 (user): removed the three hadoop Docker images to free disk;
  merged `test/m6a-step3` (c9b95fb).
- 2026-12-05 (auto, step 4): feedback returns 204; `rating` is -1 or 1
  (👍/👎); `tag` matches `behavior_text` (no tags are extracted yet);
  `limit` 1..500, default 100; history needs the DB (503 otherwise).
- 2026-12-05 (auto): keep E9 as the served config: on test it ties E7
  (all CIs hold 0) and it fixes the red-light/vehicle cases found live;
  its "xe bánh xích" miss goes to M7 with the colloquial slice (no test
  rerun in M6a, SPEC §11.4).

## Needs your input

- [x] 2026-12-04 — **SPEC §11.3 ablation row E8.** User chose (a), with E9
  too (2026-12-05). Retrieval with the
  rewritten query is a new ablation row; SPEC lists E1–E7. Options: (a)
  add "E8 = E7 + retrieval with the rewritten query" to §11.3 with the PR;
  (b) keep it out of the SPEC table, README only. Recommend (a): the
  ablation table is the project's claim, so every row belongs in the SPEC.
  Blocks: the PR.
- [x] 2026-12-04 — **Colloquial-behavior slice.** User chose (a): M7. Retrieval with the
  rewritten query targets street words ("vượt đèn đỏ", "kẹp ba", "lạng
  lách"); the benchmark has none, so dev shows no gain (Recall@10 already
  1.00). Options: (a) add 20–30 such questions with gold you review, in
  M7 (eval set to 300); (b) add them now in M6a before the test run; (c)
  none, report E8 as "no measured change". Recommend (a): M7 already
  grows the set and reviews gold, and M6a keeps its one test run. Blocks:
  nothing in M6a.
- [x] 2026-12-04 — **Which models the API serves (step 2).** User chose (a) ONNX int8 (2026-12-04). The API still
  runs the torch models. On dev, int8 costs no measurable quality
  (fine accuracy −0.01 [−0.04, 0.00], one answer of 117 flips) and peaks
  at ~2.1 GB RAM vs ~5.3 GB for torch, which does not fit the planned
  4 GiB container (§8.1); speed on this laptop was too noisy to rank.
  Options: (a) API serves ONNX int8 (SPEC §8.1's choice), corpus
  embeddings recomputed with it; (b) ONNX fp32 (same answers as torch,
  ~3.3 GB, tight in 4 GiB); (c) keep torch. Recommend (a): it is what the
  SPEC already decided, the dev cost is within noise, and it is the only
  option with headroom in 4 GiB. Blocks: step 3 (the DB stores the
  vectors of the chosen model).
- [x] 2026-12-04 — **Langfuse keys (step 4).** Keys added by the user
  2026-12-05 (region `jp`); traces and feedback scores verified. User agreed (2026-12-05):
  build tracing as a no-op without keys; keys come later, before the PR. Tracing needs a Langfuse
  Cloud project; you create it and put the keys in `.env` (never read by
  the agent). Until then tracing is a no-op. Blocks: the tracing proof only.

Carried to the M6b plan (still open):

- [ ] 2026-12-04 — **M6b UI direction (before M6b starts).** SPEC §10 fixes
  what the UI holds; how it looks is yours to decide. Answer: (1) style —
  minimal chat or legal-lookup page; light/dark; (2) mood and main color —
  formal or modern/friendly; (3) layout — multi-turn chat or one question
  per result page; citation panel right or below; (4) 2–3 reference sites,
  each with the trait to learn ("how X shows citations"); (5) audience
  first — portfolio/CV or real users. Blocks: M6b mockups.
- [ ] 2026-12-04 — **M6b tooling (you install; it grants agents tools).**
  Claude: `pnpm dlx shadcn@latest mcp init --client claude`, then `/mcp`.
  Codex: add `[mcp_servers.shadcn]` (`command = "npx"`,
  `args = ["shadcn@latest", "mcp"]`) to `~/.codex/config.toml`; install
  OpenAI's `frontend-skill` (check its name in `openai/skills` first).
  Recommend both: shadcn/ui is the SPEC §8.2 choice, and a blind
  Claude-vs-Codex mockup is fair only if Codex has design guidance too.
  Blocks: nothing (mockups can start without them).

## M6b proposal (draft for its own plan)

Agreed with the user 2026-12-04; becomes `docs/plans/active/m6b-*.md`
when M6a is merged. Authority: SPEC §10 decides content, §8.2 the stack;
`DESIGN.md` only the look (tokens, type, spacing, components); a conflict
goes to the user, SPEC wins until then.

1. Inputs: the UI-direction answers and references above.
2. `DESIGN.md` (Google Labs DESIGN.md format, `ecc:design-system`):
   tokens, a font checked on real Vietnamese text ("Tước quyền sử dụng
   giấy phép lái xe từ 01 tháng đến 03 tháng"), negative list (purple
   gradients, decorative cards/badges/shadows, heavy motion, centered
   marketing hero). If design dials are used: low variance and motion,
   medium density (taste-skill defaults 8/6/4 are for landing pages).
3. Blind mockups: Claude and Codex each build one static mockup alone
   (user OK for the Codex build, `cap:arena-build`), real content only:
   the M5 `/api/ask` answers (red light, helmet, divorce refusal).
4. Human taste gate: the user picks or merges (annotate with
   `ecc:plan-canvas`).
5. Build (Vite + React + TS, Tailwind + shadcn/ui, TanStack Query,
   `openapi-typescript`) with a dev-only `/playground` showing every
   component in every state: loading, streaming, empty, error, waking-up
   (cold start), refusal, low confidence, out-of-range date, success,
   hover, focus.
6. Visual loop per section: render → screenshot (Chrome DevTools MCP /
   Playwright) → fresh-context Codex review with screenshots or repro
   steps → one scoped fix round; at most two rounds per section.
7. Stop when: every state is in the playground, axe/Lighthouse shows no
   serious accessibility issue (keyboard flow, WCAG 2.2 AA contrast),
   Vitest + one Playwright E2E pass, and the user approves. Then save a
   few approved screenshots as baselines (fonts differ Windows vs CI
   Linux, so few), and deploy (Bicep, GitHub Actions OIDC, budget alerts,
   cold start measured).

Skipped on purpose: custom illustrations, Agentation (Chrome DevTools MCP
and plan-canvas cover it), extra community taste skills (conflicting
rules), Storybook (the playground route is enough).

## Validation

- Focused proof: Test-author suites per step; done command.
- Integration: dev runs with paired CIs; `docker compose up` + `/api/ask`.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Merged as PR #24 (`0b116ae`). Verified (2026-12-05):

- Steps 1–4 done with Codex acceptance tests first and review fixes with
  regression tests; done command green with Postgres (see Progress).
- `docker compose up` serves E9 from Postgres + pgvector with the ONNX
  int8 models (1.8 GiB RAM); `/api/ask`, SSE, feedback and Langfuse
  traces and scores checked live once each.
- Test split, one run: E9 vs B1 fine accuracy +0.54 [+0.39, +0.72]; vs E7
  inconclusive on every metric (−0.02 [−0.11, +0.07]).

Limits: E8's gain is unmeasured until M7's colloquial slice; the vehicle
filter drops "xe bánh xích" questions (Article filed under cars); the
rate limiter and ask slots are per process (one replica); live latency
is M6b's (Azure).

Debt (shortcuts with their upgrade trigger): in-memory rate limiter →
DB/Redis when more than one replica; DB reload needs an API restart →
reload endpoint or versioned chunks if reloads become routine; ONNX cache
keys lack an artifact fingerprint → add it when exports change often.

Follow-up: M6b (SPA + Azure deploy) from the proposal above; M7 fixes
the vehicle-filter miss with the colloquial slice.
