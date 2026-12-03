# Execution Plan: M4 retrieval ablation E1–E5

Date: 2026-12-03

## Status

Completed 2026-12-04 (PR #19, squash commit `05afaf5`, tag `m4`)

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

- [x] 0. Housekeeping: local `docs/close-m3-plan` deleted (tree equal to
  `main`); `.env.example` committed at the user's request (317a491).
- [x] 1. Consolidate deferred chains + Law 88/2025 (team mode). Codex
  Test-author tests on `test/m4-step1` (d9d763f acceptance, 244478d
  review regressions; 24 tests; merge waits for the user's OK); Lead tests
  `tests/test_consolidate_staged_amendments.py`. Codex review of 8fdcaa9:
  2 high + 4 medium fixed in f49d4e5, 1 medium kept (pre-existing M2
  behavior: an inserted unit's quoted label is not checked against the
  command, "1a" vs "2a"), 2 low already tracked. After fixes, measured:
  168/2024 89.7% (52/58, 165 amended versions, no partly staged command),
  36/2024 87.1%, 35/2024 100%, 15/2012 93.9%; check.sh 406 passed with
  the Codex tests. Before the review, measured:
  commands applied 168/2024 86.2% (50/58, 156 amended versions),
  36/2024 87.1% (27/31), 35/2024 100% (12/12), 15/2012 93.9% (168/179,
  67/2020 + 88/2025); 100/2019, 46/2016, 23/2008, 123/2021 outputs
  byte-identical to before; 118/2025 export 214 → 59 provisions;
  `validate_dataset` v1: 179 samples, 0 problems; check.sh 399 passed.
- [x] 2. Citation precision fix, paired bootstrap, rescore B0/B1 (team
  mode). Codex Test-author tests on `test/m4-step2` (dab7ce1 … 33fc7df;
  51 tests; merge waits for the user's OK). Codex review of 11a926c: 5
  fixed with Codex regression tests (output path from the folder name, not
  `run_id`; missing `dataset_sha256`/`split` refused; repeated ids refused;
  `!`/`?` end a segment; JSONL read by `
` only, also in `rescore.py`),
  2 dismissed (Decisions). Rescore (06646f1): only B1 test changes,
  citation precision 0.2276 → 0.2235 [0.12, 0.33], n 54 → 55. Code: `citation_attempts`,
  `citation_precision(..., unparsed)`, `paired_bootstrap_diff`,
  `paired_summary`, `eval/compare.py`; SPEC v0.12. Measured: check.sh 438
  passed with the Codex tests; the four stored runs hold 1 attempt in all
  (B1 test).
- [x] 3–7. E1–E5 implemented (team mode; Lead built, Codex Test-author,
  Codex reviewer + ecc rag-pipeline-reviewer). Commits d6fb0c2 index
  (E1), fc39325 hybrid + `bm25s`/`pyvi` (E2), 8f00489 period parser (E3),
  5b639a7 expansion (E4), d0e1adc reranker (E5), e41447b E configs in
  `run_eval`, 4fa14cf, d5013e7 review fixes (Decisions). Codex tests on
  `test/m4-steps3-7` (369a9a9, 7b9dbe4, 92f7168; 66 tests; merge waits for
  the user's OK): 17 regression tests fail on 4fa14cf, pass on d5013e7.
  Measured: 5,762 chunks; every gold id has a chunk valid in its
  question's parsed period, and every sample's `as_of` lies in that
  period (179/179); decree reference graph 1,976 edges;
  `validate_dataset` v1 179 samples, 0 problems after re-consolidation
  (JSON now in reading order); check.sh 523 passed with the Codex tests.
- [x] 8. Dev + test runs, README, Result, branch review. Dev runs
  (988aa58) and test runs, one per config with the user's OK (4329db1);
  B1 → E1 gap analysis; README ablation table; Result (86ac8ed); codex
  branch review: 6 findings, 4 fixed (dd43c91–6295a32), 2 deferred
  (Decisions 2026-12-04); dev rerun (558cf53). PR opened with the user's OK.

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

- 2026-12-03 (auto): Article context carries the clause too ("Sửa đổi …
  một số điểm của khoản 5" → points of cl. 5); without it 238/2026 and
  118/2025 point commands lost their clause (measured: 7 of 14 168/2024
  problems).
- 2026-12-03 (auto, superseded by review fix f49d4e5: such commands are
  now split by date, one command per start date) an amendment that writes
  staged dates into the amended decree's effective-date Article (238/2026 Art. 18 → 168/2024
  Art. 53(3), (4)) moves the commands whose units all fall under them to
  that date (camera points from 2028-01-01 / 2029-01-01, corpus.md). A
  command whose units have several start dates is not split (v1): it is
  applied on 238/2026's date and reported as "partly staged amendment"
  (2 commands: Art. 7 cl. 1(c) points l, m; Art. 11 cl. 1 new cl. 9a).
- 2026-12-03 (auto): insert "vào trước" keeps a reading-order hint
  (`Consolidation.before`), so 168/2024 Art. 6 reads cl. 1a before cl. 1.
- 2026-12-03 (auto, contract): the ≥ 90% applied bar is not met by
  168/2024 (86.2%) and 36/2024 (87.1%). Accepted for M4: every command
  not applied is listed as a problem (none silent); the misses are a
  combined amend+insert form ("Sửa đổi khoản 18 và bổ sung khoản 18a"),
  points quoted as content, a "k1)" label, phrases spanning units, and
  168/2024 Art. 32(1)(b) with no fixed start (M2 limit). None is in v1
  gold.
- 2026-12-03 (auto, Test-author ruling): "one phrase edit per listed
  target" in the card meant the M2 shape (one Command, every target);
  the Codex test was revised by the Test-author, not by the Builder.

- 2026-12-03 (auto): an unparseable citation attempt is an article
  mention ("Điều N") outside any parsed citation with no document number
  after it in its segment (newline, `;`, or `.` + space). Measured on the
  stored runs: most unparsed mentions are correct list citations ("khoản 1
  Điều 3 và khoản 1 Điều 47 Luật 36/2024/QH15"); counting those would
  penalize the parser's gap, not the answer.
- 2026-12-03 (auto): paired differences come from a separate CLI,
  `eval/compare.py RUN BASE`, writing `paired-vs-<base run_id>.json/.md`
  into the run folder; works on stored runs, no model calls.
- 2026-12-03 (auto, Test-author ruling): case "Điều 6
Luật 36/2024/QH15"
  is a parsed citation (M3 parser allows a newline), so it is no attempt;
  the Codex test was revised by the Test-author.

- 2026-12-03 (auto, review triage): dismissed — paired refusal
  precision/recall (corpus-level ratios, no per-question value to pair;
  `refusal_correct` is paired); 2-decimal rounding in the paired markdown
  (the JSON keeps exact values, README uses 2 decimals too). No second
  review round: the fix diff is small and every fix has a Codex test.

- 2026-12-03 (auto, SPEC detail flagged): E3 filters by a period, not a
  single date: group C asks "từ 01/01/2020 đến nay" (measured: 15 of 16
  dev C questions), which one `as_of` cannot answer. A plain date is the
  period (d, d), so B questions behave as §7.2 says.
- 2026-12-03 (auto, SPEC order flagged): E5 reranks the fused hits, then
  expansion attaches to the top 5. §7.2 draws expansion before rerank; a
  cross-encoder scores "Thực hiện hành vi quy định tại điểm e khoản 5 …
  còn bị tịch thu" low against a fine question, so it would drop the
  provisions expansion exists to add. Revisit if E4 helps and E5 hurts.
- 2026-12-03 (auto): `retrieved` for metrics stays the ranked top 10;
  expansions go to the context only, so E4's retrieval metrics equal E3's
  and its effect shows in the answer metrics.
- 2026-12-03 (auto): `bm25s` and `pyvi` are main dependencies (product
  retrieval, §8); measured: both install and run on Python 3.12/Windows.

- 2026-12-03 (auto, review triage steps 3–7; Codex reviewer + ecc
  rag-pipeline-reviewer): fixed in d5013e7 — empty retrieval scored None
  (now 0 for retrieving configs); "từ ngày … đến nay", "từ 2022 đến ngày
  …" (C002 lost its gold chunk, measured), bare `m/yyyy`, "năm yyyy" in a
  document name, year 0; expansion via clause/article ancestors,
  round-robin cap, decrees only (15/2012 lists remedial measures in
  general: 205 edges to one Article, measured); consolidated JSON exported
  in reading order (inserted "2a"/"1a vào trước" were appended last); 143
  chunks over 512 tokens → bge-m3 at 2048, reranker at 1024 (names carry
  the length, so caches never mix); empty own-content units dropped.
  Dismissed — `current` = max `as_of` is the dataset's pinned date (M3
  behavior, same for B1); rerank/expand order (Decision above); duplicate
  BM25 query tokens (standard BM25 query weighting); several versions in
  top 10 (C needs them). For the Result: E1 differs from B1 in corpus
  (consolidated versions vs enacted text) and in chunking, and a law
  Article chunk credits every clause id it holds (as B1's packed chunks
  do); temporal precision for E means "interval holds `as_of`".

- 2026-12-04 (user): codex branch review triage. Fixed with regression
  tests: P1 amending Articles whose commands were consolidated are no
  longer indexed (dd43c91; 5,627 → 5,456 chunks; 238/2026 keeps only
  Articles 20–21); P3 a year after a numbered document counts as a date
  (2481b6a); P4 an expansion must overlap the hit version (43e46f4); P6
  `compare.py` refuses runs with different `current` (6295a32). P1 option 1:
  dev E1–E5 rerun after the fixes; test numbers stay as measured before them
  (test runs once per milestone), and the README says so. Deferred: P2
  (a point in force before its Article, e.g. 35/2024 Art. 42(2) a, b from
  2024-10-01; no v1 question uses it) and P5 (phrase edits without
  "Điều N"; none in the corpus, all 14 name their Article). Measured after
  the fixes: every gold id still has a chunk in its question's period, and
  every `as_of` lies in its parsed period (179/179).

## Needs your input

- [x] 2026-12-03 — (user: yes; squashed, branch deleted) Merge the Codex step 2 tests (`test/m4-step2`, 51
  tests in `tests/test_eval_paired.py` and
  `tests/test_eval_citation_attempts.py`, passing on this branch) into
  `feat/m4-retrieval-ablation`? (ADR 0001 rule 8 / agents.md: needs your
  OK.) Blocks: nothing; without them the branch keeps no test for step 2.

- [x] 2026-12-03 — Download Law 88/2025/QH15 into `data/raw/` (done by
  the user; sha256 `9062486f…e8d0`).
- [x] 2026-12-03 — (user set it, 60a72fd) Law 88/2025 `source_url` in `data/sources.yaml` is a
  TODO: which official page did the file come from? Blocks: nothing
  (`fetch` verifies the hash, not the URL).
- [x] 2026-12-03 — (user: commit it; only `.env*` file allowed to be
  pushed; 317a491) `.env.example`: a hook denies the agent reading it, so
  the agent cannot check it holds names only. Commit it yourself, or say
  it holds no values and the agent commits it. Blocks: clean (`dirty:
  false`) eval runs in step 8.
- [x] 2026-12-03 — (user: yes; squashed as 83f66e5, branch deleted) Merge the Codex tests (`test/m4-step1`, 17 tests,
  passing on this branch) into `feat/m4-retrieval-ablation`? (ADR 0001
  rule 8 / agents.md: needs your OK.) Blocks: nothing.
- [x] 2026-12-03 — (user: fix it; SPEC v0.11, b33ca47) SPEC corpus.md says Law 88/2025 amends 15/2012 from
  "2025-07-01 (year to confirm)"; its Art. 2(1) confirms 2025-07-01.
  Update the SPEC row and changelog? Blocks: nothing.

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

## Interfaces (steps 3–7)

Configs are cumulative (§11.3): E1 = point chunks, dense only; E2 = E1 +
BM25/RRF; E3 = E2 + period filter; E4 = E3 + expansion; E5 = E4 + rerank.
Prompt, chat model, `k_context` 5 and `K_RETRIEVE` 10 stay as in B1, so
only retrieval changes between rows.

`src/luatgt/ingest/index.py` (step 3)
- `Chunk(id, text, document_id, provision_ids: tuple[str, ...],
  valid_from: date, valid_to: date | None)`, frozen; `valid_to` exclusive.
  `id` = `f"{unit_id}@{valid_from.isoformat()}"`.
- `doc_label(document_id)`: id containing `/QH` → `"Luật <id>"`, `/NĐ-CP` →
  `"Nghị định <id>"`, else the id.
- `chunk_document(document_id, provisions: Sequence[Provision], versions:
  Sequence[Version], count_tokens: Callable[[str], int], limit: int = 800)
  -> list[Chunk]`. Units: a decree (id without `/QH`): every provision with
  no child in `provisions`. A law (`/QH`): every Article; when any of its
  chunk texts has `count_tokens(text) > limit`, that Article is split: one
  unit per Clause (with its Points), plus the Article's own content as a
  unit when non-empty.
- Intervals: a unit's chunks split at every `valid_from`/`valid_to` of the
  unit, its ancestors and (law units) its descendants; a piece exists where
  the unit itself has a version; descendants appear only where valid;
  adjacent pieces with identical text merge. One chunk per piece, unfiltered.
- `provision_ids`: decree leaf → `(unit,)`; law Article → the Article, then
  every Clause and Point in its body in document order; law Clause unit →
  the Clause, then its Points; Article own-content unit → `(article,)`.
- `text`, lines joined by `\n`, empty lines dropped:
  `[<doc_label> > Điều <a>. <article heading> > Khoản <k> > Điểm <p>]`
  (path stops at the unit's level; heading from the Article version valid
  on the piece); for a Point unit, its Clause's content; the body (decree
  leaf: its content; law unit: own content, then `"<k>. <content>"` per
  Clause and `"<p>) <content>"` per Point); last line `Hiệu lực: từ
  dd/mm/yyyy đến nay` or `... đến hết dd/mm/yyyy` (`valid_to` − 1 day).
- `load_chunks(count_tokens, folder=Path("data/processed/consolidated"))`:
  `chunk_document` over every `*.json` (sorted by file name).

`src/luatgt/retrieval/hybrid.py` (step 4)
- `tokenize(text) -> list[str]`: `pyvi` `ViTokenizer.tokenize(text.lower())`
  split on whitespace; tokens without a letter or digit dropped.
- `rrf(rankings: Sequence[Sequence[int]], k: int = 60) -> list[int]`: score
  Σ 1/(k + rank), rank from 1; score desc, ties by lower index.
- `Bm25(texts, tokenize=tokenize).search(query, k, allowed: Collection[int]
  | None = None) -> list[int]`: `bm25s`; only score > 0; ties by index;
  `allowed` limits the result to those indices.
- `Dense(vectors: np.ndarray, embedder).search(query, k, allowed=None)`:
  dot product with the normalized query vector; ties by index.
- `hybrid(query, bm25, dense, k=30, allowed=None)`:
  `rrf([dense.search(...k...), bm25.search(...k...)])[:k]`.

`src/luatgt/retrieval/temporal.py` (step 5)
- `question_period(question, current) -> tuple[date, date]` (inclusive):
  date forms `d/m/yyyy`, `d-m-yyyy`, `ngày d tháng m năm yyyy` (one day);
  `tháng m/yyyy`, `tháng m năm yyyy` (whole month); `năm yyyy` (whole
  year); impossible dates ignored. "(kể) từ <date> đến|tới nay|giờ|bây
  giờ|hiện nay|hiện tại" → (start of date, `current`). Else any dates →
  (earliest start, latest end). None → (`current`, `current`).
- `overlaps(valid_from, valid_to, period) -> bool`.

`src/luatgt/retrieval/expand.py` (step 6)
- `load_graph(folder) -> dict[str, list[tuple[str, date, date | None]]]`:
  target provision id → (referencing provision id, version interval), from
  `references.extract` over every version; kept only when the target
  exists and the referencing version's content, or its parent's content in
  any version, contains "hình thức xử phạt bổ sung", "trừ điểm giấy phép" or
  "biện pháp khắc phục hậu quả" (additional penalties, point deductions,
  remedial measures — not "trừ các hành vi" exclusions).
- `expand(hits, chunks, graph, period, limit=5) -> list[Chunk]`: per hit in
  order, per id in `hit.provision_ids`, per graph entry overlapping
  `period`: chunks holding the referencing id that overlap both `period`
  and that entry's interval, not already in `hits` or the result; at most
  `limit` in total.

`src/luatgt/retrieval/rerank.py` (step 7)
- `Reranker` protocol: `name`, `score(query, texts) -> list[float]`.
- `BgeReranker`: `BAAI/bge-reranker-v2-m3` at a pinned revision,
  sentence-transformers `CrossEncoder`, fp32, max length 1024 (name ends `#max1024`), lazy import; E embeds with bge-m3 at 2048 tokens.
- `CachedReranker(inner, path)`: JSON cache, key sha256 of (inner.name,
  query, text) length-prefixed; scores only misses; atomic write.
- `rerank(query, chunks, reranker, k) -> list[Chunk]`: score desc, ties by
  input order.

`eval/baselines/e.py` + `eval/run_eval.py`
- `Passage` gains `valid_from: date | None = None`, `valid_to: date | None =
  None`; `_valid` uses the interval when `valid_from` is set (B1 unchanged).
- `E(name, chat, embedder, chunks, *, graph=None, reranker=None,
  cache_dir=None, tokenize=tokenize)`; flags from the name (E1…E5).
  `answer`: period (E3+) → allowed indices; ranked = dense top 30 (E1) or
  `hybrid` (E2+); E5 reranks all 30; context = ranked[:5] + `expand` (E4+);
  `Answer.retrieved` = ranked[:10]. Embeddings cached like B1 under
  `data/processed/e/`.
- `run_eval.py --config E1..E5`; `main(..., chunks=None, graph=None,
  reranker=None)` for fakes; run record adds `reranker`, `k_candidates`.

## Validation

- Focused proof: unit tests per step (chunker, RRF, date parser, filter,
  expansion, paired bootstrap); fixture tests for new chains.
- Integration or end-to-end proof: `eval/tests/` smoke eval with fakes for
  E1–E5; dev and test runs stored in `eval/reports/`.
- Repository-required checks: `bash scripts/check.sh`.

## Result

Test split, 62 questions, one run per config (2026-12-03, commit ab21209;
runs `eval/reports/E{1..5}-test-*`, paired comparisons vs B1 and vs the
previous step in each run folder). Full tables: README "Results".

| Config | Fine acc. | Citation P | Recall@10 | MRR | Temporal P | Fine acc. vs B1 (paired) |
|---|---|---|---|---|---|---|
| B1 | 0.37 | 0.22 | 0.65 | 0.40 | 0.45 | – |
| E1 | 0.85 | 0.90 | 0.96 | 0.65 | 0.40 | +0.48 [+0.33, +0.63] |
| E2 | 0.83 | 0.80 | 0.91 | 0.65 | 0.44 | +0.46 [+0.30, +0.61] |
| E3 | 0.91 | 0.87 | 0.95 | 0.85 | 0.91 | +0.54 [+0.41, +0.70] |
| E4 | 0.89 | 0.78 | 0.95 | 0.85 | 0.91 | +0.52 [+0.37, +0.67] |
| E5 | 0.93 | 0.85 | 1.00 | 0.91 | 0.90 | +0.57 [+0.41, +0.72] |

Per step (paired vs the previous config, test; dev agrees in direction):

- E1 (point chunks, consolidated corpus): the largest step. Gap analysis
  over dev + test (`fine_accuracy` scored, n = 131): E1 right and B1
  wrong on 70, the reverse on 2. Of the 70: 46 had no gold provision in
  B1's top 5 (retrieval); 24 had one, and in 19 of those the B1 passage
  lacked the gold provision's Article (no "Điều N" or heading). With a
  gold provision in the top 5, B1 is right 29/54, E1 110/119. Not a
  credit artifact: every E1 gold-matching passage in A–C holds exactly
  one provision id (B1: 12.7 on average). Corpus and chunking change
  together, and the header is not ablated separately.
- E2 (+BM25/RRF): no gain; citation P −0.11 [−0.20, −0.02]; colloquial
  fine accuracy 0.70 → 0.40.
- E3 (+period filter): fine acc. +0.09 [+0.02, +0.17], MRR +0.20,
  temporal P +0.48. The only step that clearly helps answers.
- E4 (+reference expansion): citation P −0.09 [−0.18, −0.02] (the model
  cites added penalty clauses gold does not list); fine acc. unchanged.
- E5 (+reranker): citation P +0.09 [0.00, +0.18], MRR +0.05; fine acc.
  +0.04 not shown. Cost: about 1 h CPU for 62 questions, 2 h for dev 117.
- C (cross-period, n = 9): 0.67–0.78 for every E config; temporal P on C
  below B1 (E5 −0.14), because an E chunk counts only when its interval
  holds `as_of`.

Branch review fixes (Decisions 2026-12-04): dev rerun after them
(558cf53). Paired against the earlier dev runs, every metric moves by at
most 0.05; fine accuracy E1–E5 0.87, 0.91, 0.95, 0.94, 0.95; vs B1
+0.54 to +0.62. Step directions hold, except E2 citation P on dev (now
+0.00 vs E1). Amending passages in the top 5 dropped from up to 18/117
questions (E5) to at most 1/117 (an in-force Article kept on purpose).
The test numbers above predate the fixes.

Follow-ups (not in M4): run E4 with expansions kept out of the citation
candidates, or drop it; try E3 without BM25 (dense + filter); a temporal
precision for C that credits every gold period; a header ablation to
split E1's gain. Validation: `bash scripts/check.sh` (see the commit).
