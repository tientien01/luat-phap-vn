# Execution Plan: M3 eval set v1 and baselines B0, B1

Date: 2026-12-02

## Status

Active — steps 1–10 done; left: push, PR (user's OK), squash merge

Complexity: Large (new `eval/` tree, new dependency group, LLM layer,
human-in-the-loop dataset). Gate 1 applies.

## Outcome

Roadmap §13 M3 "done when": baseline numbers **with 95% bootstrap CIs**,
per group A–E and for the colloquial subset, for B0 (closed-book LLM) and
B1 (naive RAG), on dev and test, before any improvement. Concretely:

- `eval/data/luatgt-temporalqa-v1.jsonl`: ≥150 human-reviewed questions,
  stratified dev/test split, ≥20% `style: colloquial`.
- `uv run python eval/run_eval.py --config B0|B1 --split dev|test` writes
  `eval/reports/<run_id>/` (JSON + markdown table, config, commit hash,
  model IDs, prompt version, dataset version).
- README results table rows B0, B1.

## Context

- Product authority: [§11 Evaluation](../../product/evaluation.md)
  (schema, groups, metrics, split, CIs, DeepEval), [§13 Roadmap](../../roadmap.md),
  [§8 Stack](../../architecture/stack-deployment.md) (bge-m3, Azure OpenAI,
  `eval` dependency group), [§12 Layout](../../architecture/repo-layout.md)
  (`eval/`, `src/luatgt/llm/`).
- Input data: M2 output `data/processed/consolidated/<doc_slug>.json`
  (provisions, versions, problems), written by
  `src/luatgt/ingest/consolidate.py` `main()`; point-in-time lookup via
  `consolidate.as_of` / `article_text`. Raw document text via
  `luatgt.ingest.text.document_lines(doc)` over `load_manifest()` (12
  documents; `336/2025/NĐ-CP` is `amendments-only`). M2 limitations in
  [m2-consolidation.md](../completed/m2-consolidation.md#result).

## Patterns to Mirror

| Category | Source | Pattern |
|---|---|---|
| Naming | `src/luatgt/ingest/consolidate.py:676` | `snake_case` modules and functions; files named by `doc_slug` (ASCII, `Đ`→`D`) |
| Errors | `src/luatgt/ingest/fetch.py:27,53` | `class ManifestError(ValueError)`; messages prefixed with `where` (path + entry) so the bad record is named |
| CLI / logging | `src/luatgt/ingest/consolidate.py:681` | `main() -> int`, `utf8_stdio()` first, one `print` summary line per item, problems to `stderr`; no `logging` module |
| Data access | `consolidate.py:689-709` | read manifest → process → `json.dumps(..., ensure_ascii=False, indent=1, default=str)` with `encoding="utf-8"`; dataclasses + `asdict` |
| Tests | `tests/test_consolidate.py:1-35` | `tests/test_<module>.py`, plain `assert`, `FIX = Path(__file__).resolve().parent / "fixtures"`, real excerpts in `tests/fixtures/`, no network |

No eval, LLM or embedding code exists yet; no pattern to mirror there.

## Files to Change

| File | Action | Why |
|---|---|---|
| `pyproject.toml`, `uv.lock` | UPDATE | `eval` group (deepeval pinned, numpy, sentence-transformers, openai); pytest `pythonpath = ["."]` so `eval.*` imports in tests |
| `src/luatgt/llm/__init__.py`, `src/luatgt/llm/client.py` | CREATE | §12 provider abstraction; Azure OpenAI chat; fake for tests |
| `eval/__init__.py`, `eval/schema.py` | CREATE | sample dataclass, `DatasetError`, load/dump JSONL |
| `eval/validate_dataset.py` | CREATE | schema, provision IDs, group B rule, split, colloquial share |
| `eval/metrics/numbers.py` | CREATE | deterministic VND/months/points parser (§11.4) |
| `eval/metrics/retrieval.py`, `eval/metrics/answer.py`, `eval/metrics/ci.py` | CREATE | Recall@k, MRR, Temporal Precision; Fine Acc, Citation P/R, Refusal P/R (DeepEval `BaseMetric`); bootstrap CIs |
| `eval/draft.py` | CREATE | provision sampling per group + LLM drafting + review sheet |
| `eval/split.py` | CREATE | seeded stratified dev/test split |
| `eval/baselines/b0.py`, `eval/baselines/b1.py`, `eval/baselines/prompt.py` | CREATE | closed-book; 512-token dense naive RAG; shared answer prompt |
| `eval/run_eval.py`, `eval/report.py` | CREATE | CLI §11.4, run record, JSON + markdown per group with CIs |
| `eval/data/luatgt-temporalqa-v1.jsonl`, `eval/data/drafts/` | CREATE | dataset (human-reviewed) |
| `eval/reports/<run_id>/` | CREATE | committed: small JSON/MD, needed to back README numbers |
| `eval/tests/test_smoke_eval.py` | CREATE | end-to-end on 5-question fixture, fake LLM + fake embedder |
| `tests/test_eval_*.py`, `tests/fixtures/eval/` | CREATE | unit tests for validator, numbers, metrics, CIs, chunker, split |
| `README.md` | UPDATE | results table B0, B1 |
| `.env.example` | CREATE | variable names only for Azure endpoint/deployments |

## Approach

One branch `feat/m3-eval-baselines` from `main`; one commit per step after
`bash scripts/check.sh` **and** `uv run mypy eval` pass (see Needs your
input #5); PR only when M3 "done when" holds.

1. **Scaffold + schema + validator.** `uv add --group eval ...`; pytest
   `pythonpath`; `eval/schema.py` (`Sample`, `DatasetError` mirroring
   `ManifestError`); `eval/validate_dataset.py` checks fields/enums,
   provision IDs exist in consolidated JSON and have a version valid at
   `as_of`, group B gold differs from the version at the pinned current
   date, split stratified, colloquial ≥20%. Tests first on a tiny fixture.
2. **Number parser** (`eval/metrics/numbers.py`): "800.000 đồng",
   "800 nghìn", "0,8 triệu", ranges "từ 4.000.000 đến 6.000.000", months,
   points; rejects malformed amounts like "12.000.0000" (M2 follow-up).
   Table-driven tests first, phrasings copied from fixtures.
3. **Metrics + CIs.** Re-read the pinned DeepEval API docs first (§11.5);
   `DEEPEVAL_TELEMETRY_OPT_OUT=YES` set in code before import. Retrieval
   metrics in plain Python; answer metrics as `BaseMetric` subclasses;
   bootstrap (1,000 resamples, seeded). Tests with hand-made predictions
   and a known-answer CI case.
4. **LLM layer** (`src/luatgt/llm/`): `chat(messages, model) -> str` over
   the `openai` SDK's Azure client, endpoint/deployments from environment
   variables (the agent never reads `.env*`; the user fills them). A fake
   client for tests. Records model/deployment id for run records.
5. **Drafting** (`eval/draft.py`): sample provisions per group from the
   consolidated JSON (A: current fines; B: provisions whose version at a
   past date differs from the current one; C: same behavior across ≥2
   periods; D: Laws 36/2024, 35/2024 rules + point deduction; E:
   off-domain and false-premise). Gold numbers and IDs come from the
   provision text, never from the LLM. Writes `eval/data/drafts/*.jsonl`
   and a review sheet with the source text beside each sample. First,
   regenerate `data/processed/consolidated/` so the stale `*-NĐ-*.json`
   files are gone.
6. **Human review** (user): review every draft, write the colloquial
   questions, fix gold; validator must pass.
7. **Split** (`eval/split.py`): seeded stratified dev ≈ 2/3, test ≈ 1/3.
8. **B0 + B1 + run_eval.** B1 chunker: 512 bge-m3 tokens, no overlap, over
   `document_lines` of every manifest document (incl. repealed and
   amending ones); embeddings cached under `data/processed/b1/`; cosine
   top-5/top-10. Shared answer prompt with a fixed citation format, so
   Citation P/R can map citations to provision IDs. Report writer per
   group + colloquial, with CIs; run record per §11.4.
9. **Run**: dev for both configs, then test once each; README table;
   numbers and limits in Result.

Steps 1–4 do not need the LLM or human review; step 8's code can be built
and smoke-tested with fakes before step 6 ends.

## Risks And Recovery

| Risk | Likelihood | Mitigation |
|---|---|---|
| Gold built on unconsolidated chains (238/2026 → 168/2024, 118/2025 → 35/36/2024, Law 88/2025 missing) | High | Needs your input #2 |
| `eval/` not type-checked: done command runs `mypy src` only | Certain | run `uv run mypy eval` per step; Needs your input #5 |
| Human review is the bottleneck (150 reviews + ~30 colloquial) | High | build steps 1–4, 8 first on fixtures |
| No Azure deployment yet | Medium | Needs your input #1; fakes keep all code testable |
| bge-m3 fp32 download (~2 GB) and CPU embedding time | Medium | embed once, cache; a few thousand chunks |
| Test split overused | Low | test runs once per config; any rerun logged in Decisions |
| Citation format in answers not parseable | Medium | fixed citation format in prompt; unparsed citations counted as wrong, and their count reported |

Recovery: every step is a commit on the branch; the dataset is a versioned
file; reports are append-only per run_id; `data/processed/` is regenerable.

## Progress

- [x] 0. Answer Needs your input #1–#5.
- [x] 1. Scaffold, dataset schema + validator (a9e509f, 08df20e).
- [x] 2. Number parser (4b71058).
- [x] 3. Metrics + bootstrap CIs (4b71058).
- [x] 4. `llm/` layer (086765c). Tests: 2c187d0 (Test-author).
- [x] 5. Drafting script + drafts (`eval/draft.py`, tests
  `tests/test_eval_draft.py`). Run 2026-12-02 with `draft-mini`,
  `--current 2026-12-02`: 180 drafts (A60 B48 C24 D30 E18), 0 drafting
  problems, 0 per-sample validator problems; only dataset-level gaps
  (colloquial share, split) left for steps 6–7.
- [x] 5b. Apply the review and lint it: `eval/build_dataset.py` (review.md →
  `luatgt-temporalqa-v1.jsonl`: 179 samples, 64 keep / 115 fix / 1 drop,
  36 colloquial = 20.1%) and `eval/lint_dataset.py`: 26 flags, 0 open
  (13 accepted with reasons in `eval/data/lint-accepted.txt`, 13
  exception warnings).
- [x] 6. Human review (user, all 180 drafts, 118bf36) + 36 colloquial;
  lint flags resolved with the user (A001, A022 reworded).
- [x] 7. Stratified split (`eval/split.py`): 107 provision families
  (largest 15), seed 0, test 62/179 (A 20, B 17, C 9, D 10, E 6,
  colloquial 13), validator 0 problems, no clause in both splits.
  Rebuild order: `build_dataset` → `lint_dataset` → `split` →
  `validate_dataset` (build resets `split` to dev).
- [x] 8. B0, B1, `run_eval.py`, reports (38c3240..43c7e2e): team mode,
  codex tests 61 pass, codex review 7 fixed / 2 dismissed / 1 deferred.
- [x] 9. Dev + test runs (52ca572, 97bfb0f); README table; Result.
- [x] 10. Codex branch review fixes, solo (828592f): items 1–10 below;
  4 runs rescored, C = 0.00 on test for B0 and B1.

## Decisions

- 2026-12-02 (auto): eval set v1 = 150 questions in §11.1's mix, halved:
  A 50, B 40, C 20, D 25, E 15.
- 2026-12-02 (auto): dev/test = 100/50, stratified by group, seeded —
  §11.4 ratio ~2:1.
- 2026-12-02 (auto): "current" = a pinned `as_of` (the date the set is
  frozen), stored per sample, never "today" at run time — reproducible.
- 2026-12-02 (auto): B1 indexes raw text of every manifest document (incl.
  repealed and amending ones), not consolidated versions — the naive
  setting §11.3 hypothesizes fails on groups B/C.
- 2026-12-02 (auto): B1 reads text through `document_lines`, not
  `data/processed/txt/` — that folder only holds the PDF-exported
  documents (10 files, not all 12 documents).
- 2026-12-02 (auto): B1 index in memory (numpy), bge-m3 fp32 via
  sentence-transformers in the `eval` group — a few thousand chunks;
  Postgres/ONNX belong to later milestones.
- 2026-12-02 (auto): baselines live in `eval/baselines/`, not
  `src/luatgt/retrieval/` — measuring sticks, not product code.
- 2026-12-02 (auto): unit tests in `tests/test_eval_*.py` (repo
  convention); `eval/tests/` holds only the CI smoke eval (§8.5).
- 2026-12-02 (auto): `eval/reports/<run_id>/` is committed — small files,
  and README numbers must point to a stored run.
- 2026-12-02 (auto, measured): `*-NĐ-*.json` in
  `data/processed/consolidated/` are stale — `doc_slug` maps `Đ`→`D`, so
  the current run never writes them. Regenerate in step 5.

- 2026-12-02 (user): #2 (a) exclude provisions touched by 238/2026,
  118/2025, Law 88/2025 from v1 gold, tag the gap; consolidate before M4.
- 2026-12-02 (user): #3 (a) deterministic metrics only in M3.
- 2026-12-02 (user): #4 (a) the user writes ≥30 colloquial questions.
- 2026-12-02 (user): #5 (a) `mypy src eval` in AGENTS.md, check.sh, CI.
- 2026-12-02 (auto): `[tool.uv] default-groups = ["dev", "eval"]` — the
  done command unit-tests eval metrics, so a plain `uv sync` (and CI's
  `uv sync --frozen`) must install deepeval. Revisit when step 8 adds
  sentence-transformers (torch): put it in its own group then.
- 2026-12-02 (auto): DeepEval pinned `==4.3.7`; API read from the installed
  source: `BaseMetric` abstract methods are `measure` and `a_measure`;
  `LLMTestCase` has `input`, `actual_output`, `expected_output`,
  `retrieval_context`, `metadata`.
- 2026-12-02 (auto): `openai` in default dependencies (§8.6 lists it in
  the runtime group; `llm/` is product code).
- 2026-12-02 (auto): steps 1–4 in team mode: one Test-author writes all
  tests from the Interfaces section below, then three parallel Builders
  (schema+validator; numbers+metrics; llm), then one Reviewer.

- 2026-12-02 (auto, Test-author 6e46df4): contract gaps settled by the
  tests — `path:lineno` is 1-based physical lines; duplicate id reported
  at the second one; validator problems checked by prefix only;
  `fine_correct` needs equal sets per gold kind ("4 đến 6 triệu đồng"
  matches "4.000.000 đồng đến 6.000.000 đồng"); `parse_citations` keeps
  text order, point labels lowercase; `refusal_pr` gives 0.0 (not None)
  when defined and zero; `# isort: split` before first-party imports so
  ruff's import order holds before and after the modules exist.

- 2026-12-02 (auto): `recall_at_k`/`mrr` raise on empty gold (group E
  has none); step 8 skips retrieval metrics for samples without gold ids.

- 2026-12-02 (auto, review of a9e509f..4b71058): fixed — comma
  thousands ("1,000,000 đồng" crashed, "800,000 đồng" read as 800),
  "1.5 triệu", "800.000đ", unitless citation number taking a range unit
  ("Điều 7 - 800.000 đồng"), date "01 tháng 01 năm 2025" read as months,
  citations with commas / several points / a law name before "số",
  `mrr`/`recall_at_k` on empty gold now raise (was 0.0 / crash), validator
  CLI on a missing dataset or empty corpus. Regression tests:
  `tests/test_eval_review_fixes.py` (written by the Lead, not the
  Test-author). Deferred to step 8: `bootstrap_ci` gets None-free items
  (callers drop skipped scores); `chat()` returns "" on a content-filter
  block, so run_eval must flag empty answers; gold answers should not
  carry unrelated months ("trong thời hạn 12 tháng").

- 2026-12-02 (user): role mapping from step 5 on — Lead claude, Builder
  claude (codex for large separable work), Test-author codex, Reviewer and
  Skeptic codex (findings only, by risk tier), quality gate = harness,
  user only for important decisions. The agent had recommended keeping the
  Test-author on Claude until experiment T was measured; the user chose
  codex now.
- 2026-12-02 (auto): experiments R and T (`references/agents.md`) use this
  milestone's artifacts: R reviews the frozen diff a9e509f..4b71058 (8
  verified defects, fixed in e6887f4); T writes tests from a worktree at
  a9e509f and is scored on whether they fail at 4b71058.

- 2026-12-02 (user): #1 (a) small model drafts, one stronger model answers
  (B0 and B1 share it). No Azure resource yet; the user creates it.
- 2026-12-02 (auto): validator rule 2 for group C — at least one gold id
  valid at `as_of`, the others only in the corpus: a cross-period answer
  cites the repealed provision too. Step-1 contract change, Lead decision.
- 2026-12-02 (user): `.env.example` stays (it is the setup guide, tracked
  since 086765c); AGENTS.md now names it as the one `.env*` exception.
  New variables: `AZURE_OPENAI_DRAFT_DEPLOYMENT` (step 5),
  `AZURE_OPENAI_ANSWER_DEPLOYMENT` (step 8).
- 2026-12-02 (auto): drafts = plan mix + 20% spare (A60 B48 C24 D30 E18)
  so rejected drafts do not leave a group short.
- 2026-12-02 (auto): A/B/C draw only fines on road users (Article heading
  names a vehicle or pedestrians); fines on schools, garages etc. dropped.
  B/C pair a past fine (46/2016, 100/2019) with the 168/2024 fine whose
  behavior text matches ≥ 0.8 (difflib) for the same vehicle; B keeps
  pairs whose amounts differ; C keeps adjacent periods only (no gap),
  changed amounts first. C gold starts at the past version's start (e.g.
  2022-01-01 after 123/2021), so earlier periods are not in its answer.
- 2026-12-02 (auto): provisions touched by 238/2026 (→168/2024) and
  118/2025 Arts. 7–8 (→36/2024, 35/2024) are found by parsing their
  amending sentences, quoted new text removed; over-inclusive on purpose.
  Dry run (fake LLM, current 2026-12-02): 113 / 33 / 35 ids excluded;
  pools large enough for every group; 0 per-sample validator problems.
- 2026-12-02 (user): Azure set up by the user — Azure for Students,
  region Korea Central (the agent had suggested East US 2), Global
  Standard deployments `draft-mini` = gpt-4.1-mini and `answer-main` =
  gpt-4.1 (non-reasoning: `AzureChat` sends `temperature=0`), API key
  auth, API version `2024-10-21`.
- 2026-12-02 (user): step 8 in team mode — Test-author codex writes tests
  from "Interfaces (step 8)", two Claude Builders in parallel worktrees
  (baselines; run_eval + report), Reviewer codex. Risk tier high
  (reported numbers).
- 2026-12-02 (auto): sentence-transformers (torch 2.15 CPU) in a new
  `embed` group, not in `default-groups`: CI and plain `uv sync` skip
  torch; tests use a fake embedder; real B1 runs need `--group embed`.
  bge-m3 is already in the local Hugging Face cache.
- 2026-12-02 (auto): B1 chunks the parsed enacted text (`flatten` of
  `parse(document_lines)`) so every chunk knows its provision ids —
  needed for Recall@k/MRR/Temporal Precision. The LLM sees each chunk
  with its document number (else no citation is possible); the embedded
  text has no header (that is E1).
- 2026-12-02 (auto): both baselines get "today" = the dataset's pinned
  current date (latest `as_of`), not the sample's `as_of` (group B states
  its date in the question). LLM gets top 5 of 10 retrieved.
- 2026-12-02 (auto): refusal is scored per sample (`refusal_correct`) so
  every group gets a CI; split-level Refusal P/R reported as points.
- 2026-12-02 (auto): `run_eval --split test` refuses a second run of the
  same config on the same dataset unless `--allow-test-rerun` (§11.4:
  test at most once per milestone).
- 2026-12-02 (auto, codex review of 38c3240..1c25b27, 10 findings): fixed —
  Temporal Precision over all retrieved chunks, not the 5 in the prompt
  (§11.2 wording); a chunk is valid only while its enacted text is in force
  (`amended_by is None`), since B1 indexes enacted text; `run.json` written
  last (guard reads it as "finished"); git run from the code's repo and
  exit 1 without a commit (§11.4); corpus path + sha256 in the run record
  (`data/processed/` is gitignored); B1 cache written atomically, key
  length-prefixed. Dismissed — guard bypass by another `--reports` folder
  or two concurrent runs (the guard is a reminder, not a lock); argparse
  exit 2 on an unknown `--config` (usage error, not a config error).
  Deferred — `load_passages` has no automated test (needs `data/raw/`,
  gitignored); checked by hand: 12/12 documents, 1049 passages ≤ 510
  bge-m3 tokens.
- 2026-12-02 (user): codex step 8 tests merged (ADR 0001 rule 8, 43c7e2e).
- 2026-12-02 (user, after the 14-issue review analysis): C keeps two
  adjacent periods and the question names the boundary; full period chains
  in M4. D stays rules-only in v1; point deduction and rule+penalty
  questions (§11.1 D) are a v1 gap for v1.1/M4. E subtype (off-domain vs
  false premise) kept outside the schema (no `Sample` change). Fix only the
  failing samples, keep the reviewed ones.
- 2026-12-02 (auto): the user had already reviewed all 180 drafts (fixed
  questions, C gold dates "đến hết", B004 dropped, E010/E011 narrowed
  instead of dropped), so nothing is re-drafted; `draft.py` stays v1. The
  lint runs on the reviewed dataset and flags go back to the user.
- 2026-12-02 (auto): a `Văn nói` line replaces the sample's question and
  sets `style: colloquial` (no paired duplicate): 36/179 = 20.1% ≥ 20%,
  and no paraphrase pair can leak across dev/test. Adding them as extra
  samples instead would need ≥ 9 more colloquial questions (45/224).
- 2026-12-02 (auto): lint rules extra-ask, vehicle, number, pair (C, < 0.95),
  b-reuse, penalty-gold gate; exception only warns (a regex cannot tell a
  dropped exception from a reworded one); near-duplicates are not linted —
  same-behavior A/B/C questions are by design and go to one split group in
  step 7.
- 2026-12-02 (auto, measured against the sources): of the agent's lint
  proposals the user approved, five were wrong and were not applied —
  C019/C023 questions ask only text both versions share (keep); B028/B041
  are two versions of one provision with different fines (keep; b-reuse
  now means same id AND same gold); A004/A047/B022 are Art. 34 "xe quá
  khổ, quá tải, xe bánh xích" (keep "xe"; `vehicle_type` mislabels the
  Article as car because its heading says "kể cả xe ô tô"). Applied: A001,
  A022 reworded to "bị phạt bao nhiêu tiền".
- 2026-12-02 (auto): split by provision family — samples sharing a clause
  (points of a clause share its fine; A and C citing one current point)
  stay on one side; strata = groups A–E plus colloquial, each within ±1
  of round(n/3); first seed from 0 that meets it (0). Not exactly the
  §11.4 2:1 per family, but per stratum. The leak check runs in
  `validate_dataset.main` only: putting it in `validate()` broke the
  step-1 rule-5 tests (their fixtures share one gold across splits), and
  the Test-author's tests are not edited to make new code pass.
- 2026-12-03 (user): run records carry token usage before the one-shot
  test run. Contract change: `run.json` key `usage`; the Lead added it to
  the Test-author's `RECORD_KEYS` (a new key, no assertion loosened).
- 2026-12-03 (auto): group C fine accuracy = every gold change date
  (start of periods 2..n) appears as a date in the answer, and per kind the
  answer's amounts in first-mention order equal the gold periods' amounts
  in order. Exact dates only ("từ năm 2025" does not count); an extra
  period with repeated amounts is not penalized — stated as limits.
- 2026-12-03 (auto): a unitless range start borrows a multiplier unit
  only when below 1,000 ("800.000 đến 1 triệu" = 800,000 đồng).
- 2026-12-03 (auto): bge-m3 run name becomes `BAAI/bge-m3@<revision>`,
  so the old B1 embedding cache key no longer matches (recompute once,
  local only). Stored runs keep their recorded `BAAI/bge-m3`.
- 2026-12-03 (auto): `eval/rescore.py` rewrites a run's reports in place,
  keeps the original `commit`, adds `rescored.commit`; refuses a dataset
  whose hash differs from the run's.
- 2026-12-03 (auto): deferred to M4 — unparseable citation attempts are
  not counted against citation precision (metric design change; README
  limit). Deferred to v1.1 — validator rule 3 does not compare B gold with
  the current fine (v1 was human-reviewed and linted). Dismissed — the
  test-rerun guard hashes the whole file (a reminder, as in step 8).

## Interfaces (steps 1–4)

The contract the Test-author and Builders share. Changing it is a Lead
decision recorded above.

`eval/schema.py`
- `GROUPS = ("A","B","C","D","E")`, `SPLITS = ("dev","test")`,
  `STYLES = ("legal","colloquial")`.
- `class DatasetError(ValueError)`.
- `@dataclass(frozen=True) class Sample`: `id: str`, `question: str`,
  `as_of: date`, `gold_provision_ids: tuple[str, ...]`, `gold_answer: str`,
  `category: str`, `vehicle_type: str | None`, `split: str`, `style: str`.
- `load_samples(path: Path) -> list[Sample]`: JSONL, one object per line,
  blank lines skipped. Raises `DatasetError` whose message starts with
  `f"{path}:{lineno}"` for: invalid JSON, missing or unknown field, wrong
  type, value outside GROUPS/SPLITS/STYLES, non-ISO date, empty `id` or
  `question`, duplicate `id`, empty `gold_provision_ids` in groups A–D
  (group E may be empty).
- `dump_samples(samples: Sequence[Sample], path: Path) -> None`: JSONL,
  UTF-8, `ensure_ascii=False`, `\n` line ends; round-trips with
  `load_samples`.

`eval/validate_dataset.py`
- `load_corpus(folder: Path = Path("data/processed/consolidated")) ->
  dict[str, list[Version]]`: provision id → versions, from every
  `*.json` (M2 format; `valid_from`/`valid_to` ISO strings or null).
  `Version` is `luatgt.ingest.consolidate.Version`.
- `validate(samples: Sequence[Sample], corpus: Mapping[str,
  Sequence[Version]], current: date) -> list[str]`: problems; per-sample
  ones start with the sample id, dataset ones with `"dataset:"`.
  1. every gold id is in the corpus;
  2. every gold id has a version valid at `as_of`
     (`valid_from <= as_of < valid_to`, `None` = open);
  3. group B: `as_of < current`, and for at least one gold id the
     version content at `as_of` differs from the one at `current` (or
     none is valid at `current`);
  4. `dataset:` colloquial share ≥ 0.20;
  5. `dataset:` per group, test count within 1 of `round(n / 3)`.
- `main(argv: Sequence[str] | None = None) -> int`:
  `python eval/validate_dataset.py <jsonl> --current YYYY-MM-DD
  [--corpus DIR]`; problems to stderr, one summary line to stdout; exit 1
  when any problem or `DatasetError`.

`eval/metrics/numbers.py`
- `@dataclass(frozen=True) class Amounts`: `vnd: frozenset[int]`,
  `months: frozenset[int]`, `points: frozenset[int]`,
  `malformed: tuple[str, ...]`.
- `parse_amounts(text: str) -> Amounts`. VND: "800.000 đồng",
  "800 nghìn"/"800 ngàn", "0,8 triệu", "1,5 triệu đồng", "2 tỷ"; a range
  "từ 4.000.000 đồng đến 6.000.000 đồng" or "4-6 triệu" / "4 đến 6 triệu"
  yields both ends (a trailing unit applies to both). Months: "từ 01
  tháng đến 03 tháng", "từ 10 đến 12 tháng". Points: "trừ 04 điểm",
  "trừ điểm giấy phép lái xe 06 điểm". Numbers without a unit (Điều 6,
  khoản 2, năm 2024) are ignored. Dot groups that are not 3 digits
  ("12.000.0000") go to `malformed`, never to `vnd`.

`eval/metrics/answer.py`
- `parse_citations(text: str) -> list[str]`: Vietnamese citations
  "điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP", "khoản 4 Điều 7 Nghị
  định số 168/2024/NĐ-CP", "Điều 9 Luật 36/2024/QH15" (case-insensitive
  for điểm/khoản/điều; optional "của", "số"; "ND" → "NĐ") → provision ids
  as `provision_id` builds them (`168/2024/NĐ-CP#D7.K4.a`). A citation
  without a full document number is skipped.
- `citation_matches(pred: str, gold: str) -> bool`: equal, or `pred` is a
  descendant of `gold` (`gold + "."` prefix).
- `citation_precision(pred: Sequence[str], gold: Collection[str]) ->
  float | None` (None when `pred` empty); `citation_recall(...) -> float |
  None` (None when `gold` empty).
- `fine_correct(answer: str, gold_answer: str) -> bool | None`: for each
  kind (vnd, months, points) with a non-empty gold set, the answer's set
  equals it; None when gold has no numbers.
- `REFUSAL = "KHÔNG TÌM THẤY QUY ĐỊNH"`; `is_refusal(text) -> bool`
  (case-insensitive contains).
- `refusal_pr(pairs: Sequence[tuple[bool, bool]]) -> tuple[float | None,
  float | None]`: pairs of (predicted refusal, should refuse) → precision,
  recall; None when undefined.
- DeepEval metrics (`BaseMetric` subclasses, `threshold=1.0`,
  `measure` and `a_measure` set `self.score`, `self.success`):
  `FineAccuracyMetric` (`actual_output` vs `expected_output`),
  `CitationPrecisionMetric`, `CitationRecallMetric` (gold from
  `metadata["gold_provision_ids"]`). Score None → `self.skipped = True`.
  `DEEPEVAL_TELEMETRY_OPT_OUT=YES` set before importing deepeval.

`eval/metrics/retrieval.py` (a retrieved item = the set of provision ids
it covers)
- `recall_at_k(items: Sequence[Collection[str]], gold: Collection[str],
  k: int) -> float`: share of gold ids found in the union of the first k.
- `mrr(items, gold) -> float`: 1/rank of the first item holding any gold
  id; 0.0 when none.
- `temporal_precision(valid: Sequence[bool]) -> float | None`.

`eval/metrics/ci.py`
- `bootstrap_ci(items: Sequence[T], statistic: Callable[[Sequence[T]],
  float] = mean, n_resamples: int = 1000, seed: int = 0, level: float =
  0.95) -> tuple[float, float, float]`: (point, low, high), percentile
  method, numpy RNG; empty → `ValueError`; deterministic for a seed.

`src/luatgt/llm/__init__.py`
- `class ChatModel(Protocol)`: `name: str`; `chat(messages:
  list[dict[str, str]]) -> str`.
- `class LLMConfigError(RuntimeError)`: names missing variables, never
  their values.
- `AzureChat(deployment: str)`: reads `AZURE_OPENAI_ENDPOINT`,
  `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION` from the
  environment; `openai.AzureOpenAI`; `temperature=0`, `model=deployment`;
  `name = deployment`; key absent from `repr`.
- `FakeChat(reply: Callable[[list[dict[str, str]]], str], name: str =
  "fake")`: records `calls`; for tests and smoke evals.

## Interfaces (step 8)

Same rule as above. Builder 1 owns `eval/baselines/`; Builder 2 owns
`eval/run_eval.py`, `eval/report.py`; the Test-author owns
`tests/test_eval_baselines.py`, `tests/test_eval_run.py`,
`eval/tests/` and `tests/fixtures/eval/`. No network, no real model in
any test.

`eval/baselines/__init__.py`
- `@dataclass(frozen=True) class Passage`: `text: str`, `document_id: str`,
  `provision_ids: tuple[str, ...]` (provisions with any text in the chunk,
  reading order, no duplicates).
- `@dataclass(frozen=True) class Answer`: `text: str`, `retrieved:
  tuple[Passage, ...]` (ranked; empty for B0).
- `class Answerer(Protocol)`: `name: str` (`"B0"` / `"B1"`); `answer(self,
  sample: Sample, current: date) -> Answer`.

`eval/baselines/prompt.py`
- `PROMPT_VERSION = "answer-v1"`; `SYSTEM: str` (Vietnamese): answer the
  traffic-law question; cite every provision used as "điểm <x> khoản <y>
  Điều <z> <Nghị định|Luật> <số hiệu>" (the form `parse_citations` reads);
  reply exactly `REFUSAL` when the question is outside road-traffic law or
  no provision supports an answer.
- `messages(question: str, current: date, passages: Sequence[Passage] =
  ()) -> list[dict[str, str]]`: `[system, user]`; the user message holds
  `f"Hôm nay là ngày {current:%d/%m/%Y}."`, then, when passages are given,
  each as `f"[{i}] ({p.document_id})\n{p.text}"` (i from 1), then the
  question. B0 and B1 share it unchanged.

`eval/baselines/b0.py`
- `class B0`: `name = "B0"`; `__init__(self, chat: ChatModel)`; `answer`
  sends `messages(sample.question, current)` once; `retrieved=()`.

`eval/baselines/b1.py`
- `class Embedder(Protocol)`: `name: str`; `encode(self, texts:
  Sequence[str]) -> numpy.ndarray` (float32, shape `(len(texts), d)`, rows
  L2-normalized).
- `class BgeM3Embedder`: `name = "BAAI/bge-m3"`; imports
  `sentence_transformers` lazily (the `embed` group is not installed in
  CI); `max_seq_length = 512`; `count_tokens(text: str) -> int` without
  special tokens.
- `render(p: Provision) -> str`: Article `f"Điều {a}. {heading}"` plus
  `" " + text` when text; clause `f"{c}. {text}"`; point `f"{p}) {text}"`.
- `chunk_provisions(document_id: str, provisions: Sequence[Provision],
  count_tokens: Callable[[str], int], limit: int = 510) ->
  list[Passage]`: rendered lines packed greedily in the given order;
  `count_tokens("\n".join(lines)) <= limit` for every chunk; a single line
  over `limit` is split on whitespace into consecutive pieces each
  `<= limit`, never merged with other lines; every input character except
  whitespace lands in exactly one chunk. (510 + 2 special tokens = 512.)
- `load_passages(count_tokens, root: Path = Path()) -> list[Passage]`:
  every manifest document (incl. repealed and amending ones),
  `flatten(doc.id, parse(document_lines(doc, root)))` then
  `chunk_provisions`; raw enacted text, not consolidated versions.
- `class B1`: `name = "B1"`; `__init__(self, chat: ChatModel, embedder:
  Embedder, passages: Sequence[Passage], k_context: int = 5, k_retrieve:
  int = 10, cache_dir: Path | None = None)`; passage embeddings computed
  once, cached as `cache_dir / f"{key}.npy"` with `key` = sha256 of the
  embedder name and every passage text (reused when present).
  `retrieve(question: str, k: int) -> list[Passage]`: cosine top-k, ties
  by passage order. `answer`: `retrieve(question, k_retrieve)`, the first
  `k_context` go into `messages`; `retrieved` = all `k_retrieve`.

`eval/run_eval.py`
- `@dataclass(frozen=True) class Result`: `sample: Sample`, `answer: str`,
  `citations: tuple[str, ...]`, `retrieved: tuple[tuple[str, ...], ...]`
  (provision ids per ranked passage), `scores: dict[str, float | None]`,
  `empty: bool` (blank answer, e.g. a content-filter block).
- `score(sample, answer: Answer, corpus: Mapping[str, Sequence[Version]],
  k_context: int = 5) -> Result`; score keys, `None` when not applicable:
  - `fine_accuracy`: groups A–C, via `FineAccuracyMetric` (§11.5);
  - `citation_precision`, `citation_recall`: groups A–D, via the DeepEval
    citation metrics on `parse_citations(answer)`;
  - `refusal_correct`: every group, `1.0` if `is_refusal(answer) ==
    (category == "E")` else `0.0`;
  - `recall@5`, `recall@10`, `mrr`: only when `retrieved` is non-empty and
    gold ids exist;
  - `temporal_precision`: only when `retrieved` is non-empty, over every
    retrieved passage (§11.2 "retrieved chunks"); a passage is valid when
    every provision id it holds has a version valid at `sample.as_of` whose
    `amended_by` is None (the enacted text is the text in force); missing
    id = invalid. (Changed after review, see Decisions.)
- `run(samples, answerer: Answerer, corpus, current: date, k_context: int
  = 5) -> list[Result]`: in order, one `answer` call per sample.
- `main(argv=None, chat=None, embedder=None, passages=None) -> int`:
  `--config B0|B1 --split dev|test [--dataset PATH] [--corpus DIR]
  [--reports DIR] [--current DATE] [--allow-test-rerun]`. Defaults:
  dataset `eval/data/luatgt-temporalqa-v1.jsonl`, reports
  `eval/reports`, `current` = latest `as_of` in the whole dataset, chat =
  `AzureChat($AZURE_OPENAI_ANSWER_DEPLOYMENT)`, embedder =
  `BgeM3Embedder`, passages = `load_passages`, B1 cache
  `data/processed/b1`. `run_id = f"{config}-{split}-{UTC
  %Y%m%dT%H%M%SZ}"`. Exit 1 (message to stderr, nothing written) on a
  config error, an empty split, or `--split test` when a stored run has
  the same config, split `test` and dataset sha256, unless
  `--allow-test-rerun`.

`eval/report.py`
- `summarize(results: Sequence[Result], seed: int = 0) -> dict[str,
  dict[str, dict[str, float | int]]]`: slices `"A"`…`"E"`,
  `"colloquial"`, `"all"` → metric → `{"n", "point", "low", "high"}` from
  `bootstrap_ci` over the slice's non-None scores (metric left out when
  n = 0); `"all"` also holds `refusal_precision`, `refusal_recall`
  (`refusal_pr`, `{"n", "point"}`, point may be None) and `empty_answers`
  (`{"n"}`).
- `write_report(out_dir: Path, record: Mapping[str, object], results,
  summary) -> None`: `run.json` (record), `results.jsonl` (one per sample:
  id, category, style, answer, citations, retrieved, scores, empty),
  `summary.json`, `report.md` (rows = slices, columns = metrics, cells
  `"0.62 [0.48, 0.75] n=20"`, `-` when absent). UTF-8,
  `ensure_ascii=False`.
- Run record keys: `run_id`, `config`, `split`, `commit`, `dirty`,
  `chat_model`, `embedder` (None for B0), `usage` (`AzureChat` totals
  `{"calls", "prompt_tokens", "completion_tokens"}`, None for fakes),
  `prompt_version`, `dataset`,
  `dataset_sha256`, `corpus`, `corpus_sha256` (sha256 over each
  `*.json` name + bytes, sorted), `samples`, `current`, `k_context`, `k_retrieve`,
  `bootstrap` (`{"resamples": 1000, "seed": 0}`), `created_at`.

`eval/tests/test_smoke_eval.py`: `main` end to end for B0 and B1 on a
5-question fixture (one per group, one colloquial) with `FakeChat`, a fake
embedder, fixture passages and a fixture corpus in `tests/fixtures/eval/`;
the four report files exist and `summary.json` has every slice.

## Branch review (codex, 2026-12-03) — done (step 10)

`/codex:review --base main` on 4d740fc: 13 findings, triaged by the Lead
(measured = probe run on real data). Fixed in solo mode: items 1–10;
the three defer/dismiss items are logged in Decisions.

Must fix before the PR:
1. P1 `.claude/settings.json`: `.env.[!e]*` unblocks every `.env.e*` and
   still blocks `.env.example` (measured). Revert to `Read/Edit(./.env.*)`;
   the user edits `.env.example`.
2. P1 group C scored as an unordered amount set (`fine_correct`): every
   test C answer scored 1.0 states a wrong change date (C008 B0 says
   01/01/2024; C013, C015 B1 say 01/07/2024; truth 01/01/2025) —
   measured. Score per period: boundary date and each period's amounts in
   order. Rescore the 4 stored runs from `results.jsonl` (no new LLM
   calls, not a test rerun) with a new `eval/rescore.py` that records the
   scorer commit; update README and Result (C likely ~0 for both).
3. P2 `eval/draft.py` overwrites `eval/data/drafts/review.md` (the
   human review) — refuse when it exists unless `--force`.
4. P3 README: corpus prerequisites (sources, consolidation) before the
   reproduce commands.

Cheap, same round:
5. P2 `parse_amounts("800.000 đến 1 triệu đồng")` → {1e6, 8e11}
   (measured; 0 stored answers affected).
6. P2 `parse_citations("khoản 7a Điều 23 …")` → `#D23` (measured; 1 B1
   test answer has such a label) — keep letter suffixes; rescore.
7. P2 pin bge-m3 revision `5617a9f61b028005a4858fdac845db406aefb181`
   (the only cached one, used by every run) in `BgeM3Embedder`, cache key
   and run record.
8. P2 B1 cache temp file unique per writer.
9. P3 `run_id` collision: refuse an existing report folder.
10. P3 bootstrap CIs for refusal precision/recall.

Defer / dismiss (log in Decisions when applied):
- P2 unparseable citation attempts not counted against precision: metric
  design change, defer to M4; state as a limit.
- P2 validator rule 3 does not compare B gold with the current fine: v1
  was human-reviewed and linted; defer to v1.1.
- P2 test-rerun guard hashes the whole file: dismiss (guard is a
  reminder, same as the step 8 review decision).

After the fixes: done command, commit, user's OK to push and open the PR,
squash merge, move this plan to `docs/plans/completed/`.

## Needs your input

- [x] 2026-12-02 — **#1 LLM access.** Is an Azure OpenAI (Foundry)
  deployment ready, and with which models? B0 and B1 must use the same
  answer model. Options: (a) small model for drafting, one stronger model
  for answers; (b) one model for everything; (c) another provider behind
  `llm/` until Azure is ready. Recommend (a): matches §8.1, cheap.
  Blocks: steps 5, 8 (real runs), 9.
- [x] 2026-12-02 — **#2 Gold vs. unconsolidated chains.** Options:
  (a) exclude provisions touched by 238/2026, 118/2025, Law 88/2025 from
  gold in v1 and tag the gap; (b) consolidate those chains first (extra
  M2 work); (c) gold from a human reading the official text, ignoring our
  versions. Recommend (a) now, (b) before M4: keeps M3 on schedule, and
  groups B/C still get the Decree 100 → 123 → 168 periods. Blocks: step 5.
- [x] 2026-12-02 — **#3 Metrics in M3.** Options: (a) deterministic only
  (Recall/MRR/Temporal Precision, Fine Accuracy, Citation P/R, Refusal
  P/R); Faithfulness + G-Eval + judge calibration in M5 with real
  generation; (b) all of §11.2 now. Recommend (a): §11.4 prefers
  deterministic metrics, and calibration needs ~30 extra human grades.
  Blocks: step 3 scope only.
- [x] 2026-12-02 — **#4 Who writes the colloquial questions.** §11.4 says
  "written manually". Options: (a) you write ≥30 yourself; (b) the LLM
  drafts colloquial rewrites, you edit; (c) half and half. Recommend (a):
  the rule exists to avoid LLM wording leaking into questions; (b) defeats
  it. Blocks: step 6.
- [x] 2026-12-02 — **#5 Type-check `eval/`.** AGENTS.md and
  `scripts/check.sh` run `mypy src` only, so `eval/` code would pass the
  done command untyped. Options: (a) change both to `mypy src eval`
  (AGENTS.md is authority, so your call); (b) keep them, the agent runs
  `uv run mypy eval` by hand each step. Recommend (a): stricter, one line
  each, and CI then covers it. Blocks: nothing (b is the interim).

## Validation

```bash
uv run pytest tests/test_eval_*.py eval/tests -q   # focused
uv run mypy eval                                     # until #5 is decided
uv run python eval/validate_dataset.py eval/data/luatgt-temporalqa-v1.jsonl
uv run python eval/run_eval.py --config B0 --split dev
uv run python eval/run_eval.py --config B1 --split dev
bash scripts/check.sh                                # done gate
```

- Focused proof: validator, number parser, each metric, bootstrap CI
  (known-answer), chunker (every chunk ≤ 512 tokens), split (stratified,
  deterministic).
- Integration proof: `eval/tests/` smoke runs `run_eval` end-to-end on a
  5-question fixture with fake LLM and fake embedder.
- End-to-end: real B0/B1 dev and test reports under `eval/reports/`.

## Acceptance

- [x] ≥150 reviewed questions; validator passes; ≥20% colloquial (179,
  0 problems, 20.1%).
- [x] B0, B1 reports on dev and test with CIs per group A–E + colloquial
  (`eval/reports/`, 4 runs).
- [x] README table filled from stored runs (test runs B0-test-20261202T172233Z,
  B1-test-20261202T172533Z).
- [x] `bash scripts/check.sh` green; `eval/` type-checked (352 passed).

## Result

Measured, test split (62 questions), gpt-4.1, one run each:

| | B0 closed-book | B1 naive RAG |
|---|---|---|
| Fine accuracy, all | 0.20 [0.09, 0.30] | 0.37 [0.24, 0.52] |
| Fine accuracy, A / B / C | 0.25 / 0.24 / 0.00 | 0.60 / 0.29 / 0.00 |
| Citation P / R | 0.02 / 0.02 | 0.23 / 0.23 |
| Recall@10, MRR | – | 0.65, 0.40 |
| Temporal precision (B group) | – | 0.45 (0.25) |
| Refusal P / R | 0.86 [0.50, 1.00] / 1.00 | 0.83 [0.50, 1.00] / 0.83 [0.43, 1.00] |
| Tokens in / out | 16,072 / 5,561 | 187,515 / 6,888 |

- Baseline for M4/M5 is B1. Retrieval lifts current fines (A) and
  citations; point-in-time (B) barely moves and B1 retrieves mostly
  wrong-period chunks (temporal precision 0.25 on B) — the direction of
  SPEC §11.3's hypothesis, not yet shown (n = 17, CIs overlap). Dev agreed
  in direction (dev B: B0 0.47 vs B1 0.37, also overlapping).
- Rescored with the per-period C scorer (step 10): neither baseline gets
  a C question right; the answers with right amounts name the wrong change
  date. C is the clearest gap for M4.
- Known B1 failure: fixed 512-token chunks split a point from its clause's
  "Phạt tiền từ …" line (A001: right citation, wrong amount) — E1's target.
- Limits: small n (9–20 per group on test); C two periods only; D lacks
  point deduction and rule+penalty questions (§11.1 gap, v1.1/M4); gold
  excludes provisions touched by 238/2026 and 118/2025; corpus precision
  98.0% (89.5–99.6%); dev and test runs recorded `dirty: true` because
  `.claude/settings.json` and `.env.example` had uncommitted edits (no code
  change); dev runs predate token logging.
