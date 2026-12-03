# Execution Plan: M4 retrieval ablation E1–E5

Date: 2026-12-03

## Status

Active (Gate 1 approved by the user 2026-12-03)

Complexity: Large (new `src/luatgt/retrieval/`, ingest changes, new
dependencies, reported numbers). Risk tier: high.

## Outcome

Roadmap §13 M4 "done when": ablation table E1–E5 (§11.3), per group A–E
and the colloquial subset, with 95% bootstrap CIs and paired differences
against B1, on the frozen dataset v1. Concretely:

- `uv run python eval/run_eval.py --config E1..E5 --split dev|test` writes
  `eval/reports/<run_id>/` like B0/B1.
- README results table rows E1–E5, plus the paired-difference column.

## Context

- Product authority: [§11 Evaluation](../../product/evaluation.md),
  [§5 Chunking](../../product/chunking.md),
  [§7.2 Query pipeline](../../architecture/overview.md),
  [§8 Stack](../../architecture/stack-deployment.md),
  [§12 Layout](../../architecture/repo-layout.md),
  [§3 Corpus](../../product/corpus.md).
- Baseline: [M3 Result](../completed/m3-eval-baselines.md#result). B1 on
  test (62 questions): fine accuracy 0.37 (A 0.60, B 0.29, C 0.00),
  Recall@10 0.65, MRR 0.40, temporal precision 0.45 (B 0.25).
- Deferred into M4: consolidation chains and Law 88/2025
  ([M2 Result](../completed/m2-consolidation.md#result)); citation
  precision counting unparseable citations (M3 Decisions 2026-12-03).
- Code to reuse: `luatgt.ingest.consolidate` (`flatten`, `Version`,
  `as_of`), `luatgt.ingest.references` (same-document references),
  `eval/baselines/b1.py` (bge-m3 embedder, cache, `render`),
  `eval/run_eval.py` (`score`, run record, test-rerun guard),
  `eval/rescore.py`, `eval/metrics/ci.py` (`bootstrap_ci`).

## Scope

In scope:

- Consolidate the deferred chains; add Law 88/2025/QH15 to the manifest.
- Citation precision counts unparseable citation attempts; rescore B0/B1.
- Paired bootstrap difference CI (config − B1) in reports and README.
- E1 point-level chunks with context header, E2 hybrid BM25 + dense (RRF),
  E3 temporal filter, E4 reference expansion, E5 reranker.
- Dev runs per config, one test run per config, README ablation table.

Out of scope:

- LLM query understanding, structured lookup (E6), citation verification
  (E7), API (M5); refusal by rerank-score threshold (M5).
- Postgres/pgvector, ONNX int8 (M5–M6); E4b (M8).
- Dataset v1.1 (see Decisions: plan for 1b).

## Approach

One branch `feat/m4-retrieval-ablation`; one commit per step after
`bash scripts/check.sh` passes; PR only when the outcome holds.

0. Housekeeping: commit `.env.example` (variable names only) so runs are
   not `dirty`; delete the merged local branch `docs/close-m3-plan`.
1. Consolidation: `amended_document` detects whole-Article commands
   (238/2026 → 168/2024); 118/2025 Arts. 7–8 → 36/2024, 35/2024 (Arts.
   1–6, 9–10 no longer exported); 67/2020 → 15/2012; Law 88/2025 in
   `data/sources.yaml` (the user downloads the official file). Proof:
   fixture tests, new coverage report, spot check of the new chains,
   `validate_dataset` 0 problems on v1, B1 dev rerun on the new corpus.
2. Metrics: unparseable citation attempts count as wrong in citation
   precision; `paired_bootstrap_diff` (same samples, same resample
   indices, 1,000 resamples, seeded) per metric and group; rescore the
   stored B0/B1 runs with `eval/rescore.py`.
3. E1: one chunk per provision version (Point for decrees; Article for
   laws, split by Clause above ~800 tokens) with header
   `[doc > Article > Clause > Point]`, the parent clause's "Phạt tiền …"
   line and the validity interval; index holds all versions, unfiltered.
   Code: `src/luatgt/ingest/index.py`.
4. E2: BM25 (`bm25s` + `pyvi` segmentation) ∪ dense bge-m3, RRF fusion,
   top 30. Code: `src/luatgt/retrieval/hybrid.py`.
5. E3: keep chunks valid at `as_of`; `as_of` parsed from the question by a
   Vietnamese date regex, else the dataset's pinned current date.
   Oracle `as_of` reported on dev only, as a footnote.
6. E4: add provisions that reference a retrieved one (additional
   penalties, point deductions), valid at `as_of`.
   Code: `src/luatgt/retrieval/expand.py`.
7. E5: `BAAI/bge-reranker-v2-m3` (fp32, `embed` group) reranks the top
   30 → top 5; scores cached per (query, chunk).
   Code: `src/luatgt/retrieval/rerank.py`.
8. Runs: dev per config (tuning on dev only), then test once per config;
   README ablation table; Result; codex branch review before the PR.

Steps 3–7 are separable (team-mode candidates). Step 8 depends on all.

## Risks And Recovery

| Risk | Likelihood | Mitigation |
|---|---|---|
| Small n (test: B 17, C 9) hides real gains | High | paired difference CI; dev+test pooled retrieval metrics as secondary numbers; v1.1 later |
| 238/2026 commands not parseable by the current command parser | Medium | fixture tests first; unparsed commands go to `data/manual_review/` |
| Corpus change shifts B1 temporal precision | Certain | rerun B1 on dev with the new corpus; test row from M3 marked |
| Reranker on CPU is slow (~10–20 min per dev run, guess) | Medium | score cache; top 20 if needed; Azure model only as a separate ablation row |
| Date regex misses colloquial dates | Medium | table-driven tests from dataset phrasings; oracle gap on dev |
| Test split overused | Low | `run_eval` guard; reruns logged in Decisions |

Recovery: one commit per step; `data/processed/` and caches regenerable;
reports append-only per run_id.

## Progress

- [ ] 0. Housekeeping.
- [ ] 1. Consolidate deferred chains + Law 88/2025.
- [ ] 2. Citation precision fix, paired bootstrap, rescore B0/B1.
- [ ] 3. E1 point-level chunks.
- [ ] 4. E2 hybrid.
- [ ] 5. E3 temporal filter + date parser.
- [ ] 6. E4 reference expansion.
- [ ] 7. E5 reranker.
- [ ] 8. Dev + test runs, README, Result, branch review.

## Decisions

- 2026-12-03 (user): #1 (a) M4 runs on frozen dataset v1, so E1–E5 are
  comparable with the stored B0/B1 runs.
- 2026-12-03 (user): plan for 1b — dataset v1.1 in M7 (toward 300
  questions): C full period chains (46/2016 → 100/2019 → 123/2021 →
  168/2024), D point deduction and rule+penalty questions, larger B and C;
  gold may use provisions unlocked by step 1; rerun B0, B1 and the best
  config on v1.1; v1 numbers kept.
- 2026-12-03 (user): #2 (a) E3 `as_of` parsed from the question, default
  the pinned current date; oracle `as_of` only as a dev footnote.
- 2026-12-03 (user): paired bootstrap difference CI added to reporting;
  the overlapping-CI columns stay. SPEC §11.4 changelog line in step 2.
- 2026-12-03 (auto): index in memory (numpy + bm25s), embeddings cached
  under `data/processed/e/` keyed by corpus hash, model revision and
  chunking — Postgres belongs to M5–M6.
- 2026-12-03 (auto): retrieval code in `src/luatgt/retrieval/` (product
  code, §12); baselines stay in `eval/baselines/`.
- 2026-12-03 (auto): bge-m3 and bge-reranker on local CPU (no NVIDIA GPU,
  measured); an Azure embedding/reranker only as a separate ablation row
  with a SPEC note, never a silent swap.

## Needs your input

- [ ] 2026-12-03 — Download Law 88/2025/QH15 from an official source into
  `data/raw/`. Blocks: step 1 (88/2025 part only).

## Interfaces (step 1)

Measured 2026-12-03 (prototype): `amended_document` returns None for every
Article of 238/2026 (titles name the Article, not the decree: "Sửa đổi, bổ
sung một số điểm, khoản của Điều 6"), 67/2020 Art. 1, 88/2025 Art. 1 and
118/2025 Arts. 1–10 (titles name the law by name: "... của Luật Xử lý vi
phạm hành chính"). With names resolved, the law chains apply most commands
(35/2024: 12 commands, 3 unparsed); 168/2024 applies none, because 238/2026
commands omit the Article ("Sửa đổi, bổ sung điểm m khoản 3 như sau:") and
quote with straight `"` instead of `“ ”`.

`src/luatgt/ingest/fetch.py`
- `Document.amends: str | None = None`, manifest key `amends`: the one
  document an amending decree changes when its Article titles do not name
  it (238/2026 → `168/2024/NĐ-CP`). Must be another manifest id, else
  `ManifestError`.

`src/luatgt/ingest/consolidate.py`
- `LAW_NAMES: dict[str, str]`: "Luật Xử lý vi phạm hành chính" →
  `15/2012/QH13`, "Luật Trật tự, an toàn giao thông đường bộ" →
  `36/2024/QH15`, "Luật Đường bộ" → `35/2024/QH15`, "Luật Giao thông đường
  bộ" → `23/2008/QH12`.
- `amended_document(article, default: str | None = None) -> str | None`:
  None unless the title starts with "Sửa đổi", "Bổ sung", "Bãi bỏ" or
  "Thay thế". Then, in order: a document number in the title
  ("Nghị định số 100/2019/NĐ-CP"); a law named at the end of the title
  ("... của Luật X") → `LAW_NAMES[X]`, or the name itself ("Luật Cảnh vệ")
  when not in the table, so the Article counts as amending a document
  outside the corpus; else `default`.
- Article context: a command target with no "Điều N" takes the Article
  from its heading — the clause heading ("Sửa đổi, bổ sung một số điểm của
  khoản 1 và khoản 2 Điều 6 như sau:") for a point of a heading clause,
  else the amending Article's title ("... của Điều 6").
- Command forms added: "Bổ sung khoản 1a vào trước khoản 1 như sau:"
  (insert before); "Thay thế cụm từ “A” bằng cụm từ “B” tại <targets>"
  (phrase replace); straight quotes `"…"` read like `“…”`.
- `run(parsed, ends, sources_only=frozenset(), amends: Mapping[str, str] =
  {})`: `amends` maps a document id to its `Document.amends`; Articles that
  amend a document outside the corpus are not exported (118/2025 Arts. 1–6,
  9–10).

`data/sources.yaml`
- 238/2026 gains `amends: "168/2024/NĐ-CP"`; new entry `88/2025/QH15`
  (file `data/raw/88-2025-QH15.doc`, sha256 `9062486f…e8d0`, 3 Articles,
  in force 2025-07-01 per its Art. 2(1)).

Acceptance on the real corpus (Lead, measured): every chain has amended
versions; ≥ 90% of commands per chain applied, the rest listed as
problems; `validate_dataset` 0 problems on v1; 118/2025 export has no
Arts. 1–6, 9–10.

## Validation

- Focused proof: unit tests per step (chunker, RRF, date parser, filter,
  expansion, paired bootstrap); fixture tests for new chains.
- Integration or end-to-end proof: `eval/tests/` smoke eval with fakes for
  E1–E5; dev and test runs stored in `eval/reports/`.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Complete after implementation.
