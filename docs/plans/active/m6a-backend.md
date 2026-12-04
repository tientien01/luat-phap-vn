# Execution Plan: M6a Backend (M5 fixes, ONNX int8, Postgres, full API)

Date: 2026-12-04

## Status

Active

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
- [ ] 1. M5 findings 1–3. Codex tests on `test/m6a-step1` (e617d6c,
  25 tests: 18 fail on 4b11391, 25 pass on 3a135b1; merge waits for the
  user). Built 3a135b1 (`retrieve_with`, E8, per-sentence amounts,
  citation required); done command green (609 + tt-doctor). Tests merged
  (user OK, e736c75). Codex review: 3 high, 3 medium, all verified and
  fixed (see Decisions); regression tests on `test/m6a-step1-fixes`.
  First dev runs stopped before any report (fixes change E7/E8). Pending:
  regression tests, dev runs E7 / E8 rewritten / E8 both.
- [ ] 2. ONNX int8.
- [ ] 3. Postgres + pgvector + Docker Compose.
- [ ] 4. Rest of §9.
- [ ] 5. Test split, README, branch review, PR.

Risk tier: High (reported numbers, user input to external APIs, secrets).
Team mode: Codex Test-author before each behavior step, Codex Reviewer per
step, Codex branch review before the PR; `ecc:rag-pipeline-reviewer` on
steps 1–3 (profile route).

## Decisions

- 2026-12-04 (user): split M6 into M6a (this plan) and M6b (SPA + Azure),
  one branch and one PR each; team mode.
- 2026-12-04 (user, M5 #7): findings 1–3 first in M6, with new dev runs.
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
- 2026-12-04 (auto): the finding-1 winner is named E8; SPEC §11.3 gains
  the row only with the user's OK (Needs your input).

## Needs your input

- [ ] 2026-12-04 — **SPEC §11.3 ablation row E8.** Retrieval with the
  rewritten query is a new ablation row; SPEC lists E1–E7. Options: (a)
  add "E8 = E7 + retrieval with the rewritten query" to §11.3 with the PR;
  (b) keep it out of the SPEC table, README only. Recommend (a): the
  ablation table is the project's claim, so every row belongs in the SPEC.
  Blocks: the PR.
- [ ] 2026-12-04 — **Langfuse keys (step 4).** Tracing needs a Langfuse
  Cloud project; you create it and put the keys in `.env` (never read by
  the agent). Until then tracing is a no-op. Blocks: the tracing proof only.

## Validation

- Focused proof: Test-author suites per step; done command.
- Integration: dev runs with paired CIs; `docker compose up` + `/api/ask`.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Pending.
