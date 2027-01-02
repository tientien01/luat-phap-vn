# Evaluation

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 11. Evaluation

### 11.1. Benchmark `LuatGT-TemporalQA` (to be published on HuggingFace)
Target ~300 questions (in Vietnamese), grouped:

| Group | Count | Description |
|---|---|---|
| A. Current | 100 | Current fines |
| B. Point-in-time | 80 | Past violation date; answer differs from current rules |
| C. Cross-period comparison | 40 | "How has it changed over the years" |
| D. Rules/concepts | 50 | Traffic Order & Safety Law, point deduction, statute of limitations... (~15 require both a rule and a penalty citation) |
| E. Out-of-scope / traps | 30 | Off-domain questions, non-existent behaviors |

Each sample: `question`, `as_of`, `gold_provision_ids`, `gold_answer` (with numbers), `category`, `vehicle_type`, `split`, `style` (see §11.4).

Group-specific rules:
- **B:** the gold answer must **differ** from the current rules; otherwise the question does not test temporal reasoning.
- **E:** includes both off-domain questions and **false-premise traps** (in-domain behaviors with no corresponding provision).
Labeling: LLM drafts from provisions → **100% human review** → stored in `eval/data/`.

### 11.2. Metrics
| Layer | Metric |
|---|---|
| Retrieval | Recall@5, Recall@10, MRR, **Temporal Precision** (share of retrieved chunks valid at `as_of`) |
| Answer | **Fine Accuracy** (exact match on VND/months/points; group C: every change date stated, or the day before it, and the amounts of each gold period in chronological or reverse-chronological order, with extra periods older than the gold's first allowed when the answer dates them; M7 #9, all runs rescored), Citation Precision/Recall (an article mention with no document number after it in its sentence, e.g. "Điều 7 Nghị định 168", counts as a wrong citation), Faithfulness (LLM-as-judge), project-specific G-Eval criteria (§11.5) |
| Refusal | Refusal precision/recall on group E |
| System | Latency p50/p95, cost per query |
| Data | Parser coverage (%), spot-check precision (%), rule–sanction link precision (stretch) |

### 11.3. Baselines & ablation (summary table in README, full tables in docs/results.md)
| # | Configuration |
|---|---|
| B0 | LLM without RAG (closed-book) |
| B1 | Naive RAG: 512-token chunks, dense only, no temporal filter |
| E1 | + Point-level chunks with context header |
| E2 | + hybrid BM25 + dense (RRF) |
| E3 | + temporal filter (`as_of`) |
| E4 | + reference expansion |
| E4b | + rule–sanction links (stretch; dropped, decision 0002: the eval set has no dual-citation questions) |
| E5 | + reranker |
| E6 | + structured lookup |
| E7 | + citation verification |
| E8 | + retrieval with the question and its rewrite, fused by RRF (rerank still scores the question; M6a) |
| E9 | + vehicle-type filter on candidates (M6a) |
| E10 | + rerank scores the understood rewrite, not the question (M7) |
| E11 | + a comparison question with no date covers the whole corpus range, earliest date to today (M7, US-03 AC3) |
| E12 | + rerank only the top 10 fused candidates (CPU latency, §1.5; full system, with bge as the reranker; the API serves it with a smaller one on the fast path since decision 0007; picked on dev: fine accuracy +0.01 [−0.01, 0.03] vs E11). Since M8 A2 it uses answer prompt `answer-v2` (applied-date line for a past single-day question): dev, the 57 changed group B questions, fine accuracy +0.05 [0.00, 0.12]; test unchanged (paired difference 0.00), docs/results.md |

**Core hypothesis:** B1 fails substantially on groups B and C by mixing documents from different periods; E3 strongly improves those groups. This is the project's headline result. If results do not confirm it, report honestly and analyze why.

Results are always reported **per group (A–E)**, never only as an overall average, since aggregate scores hide the temporal failure mode.

### 11.4. Methodology & pitfalls

| Pitfall | Rule |
|---|---|
| Overfitting to the eval set | Stratified split by group: **dev ~200 / test ~100**. Tune prompts, thresholds and configs on dev only. Test is run **only for final reported results** (and at most once per milestone). |
| Small samples (e.g. group C = 40) | Report **95% bootstrap confidence intervals** (1,000 resamples) per metric and group; treat differences inside overlapping CIs as inconclusive. Each configuration is also compared with B1 by a **paired bootstrap CI of the difference** (same questions, same resample indices; `eval/compare.py`); a difference whose CI contains 0 is inconclusive. |
| LLM-as-judge bias | Prefer deterministic metrics (Fine Accuracy, Citation P/R). Faithfulness judge is calibrated against ~30 human-graded samples; report judge–human agreement. Judge model differs from the generation model where possible. |
| Lexical leakage from LLM-drafted questions | **20–30% of questions written manually in colloquial language** (e.g. "bị thổi phạt đèn đỏ", "uống bia lái xe"), tagged `style: colloquial`; metrics also reported for this subset. |
| Non-reproducible runs | Each run saves config, git commit hash, model IDs/deployments, prompt versions, `as_of` defaults and dataset version to `eval/reports/<run_id>/`. |
| Answer number parsing | Fine Accuracy extracts numbers from answers with a deterministic parser (handles "800.000 đồng", "800 nghìn", "0,8 triệu"); parser has its own unit tests. |

| Choosing among configurations (models, rerankers, serving setups; M9a onward) | **Non-inferiority margin fixed before the run.** A cheaper or faster configuration is acceptable when the one-sided 95% lower bound of its paired bootstrap difference in Fine Accuracy vs the reference is above **−5 points**; among acceptable configurations the cheapest wins. The margin and reference are written in the plan before the test run. |
| Questions sharing a source (M9a onward) | When several questions share a gold provision (group F draws 2–4 violations from a clause pool), the paired bootstrap **resamples clusters**: questions linked by a shared gold provision, transitively. The verdict uses the cluster CI; the per-question CI is reported beside it. Test still runs once per configuration; consistency is measured on dev (pass^3). |

Sample schema additions: `split: dev | test`, `style: legal | colloquial`.

CLI: `uv run python eval/run_eval.py --config E3 --split dev` → JSON report + markdown table (per group, with CIs).

### 11.5. Evaluation framework: DeepEval
Decision: **DeepEval** is the evaluation harness. RAGAS was the initial default but only covers generic RAG metrics; this project's core metrics are custom and benefit from DeepEval's custom-metric, G-Eval and pytest integration.

| Metric | Implementation |
|---|---|
| Recall@k, MRR, Temporal Precision | Plain Python (retrieval-only, no LLM) |
| Fine Accuracy, Citation P/R, Refusal P/R | DeepEval custom metrics (`BaseMetric` subclasses), deterministic |
| Faithfulness | DeepEval built-in faithfulness metric; **fallback:** in-house judge (claim decomposition + per-claim verification, Vietnamese prompts) if calibration shows poor agreement on Vietnamese. Both may be compared in the calibration table. |
| Project-specific criteria | **G-Eval**: (1) answer states the `as_of` date applied; (2) answer adds the more-favorable-law note when required (§4.4); (3) answer separates rule vs penalty when both are cited (§5.5); (4) disclaimer present |

Rules:
- Judge LLM: Azure OpenAI deployment, configured via `llm/` abstraction; judge model pinned and recorded per run (§11.4).
- `DEEPEVAL_TELEMETRY_OPT_OUT` set in all environments; results stay local in `eval/reports/` (no cloud upload).
- Pin the DeepEval version in `pyproject.toml`; re-check its API docs when starting M3.
- Batch runs (`run_eval.py`) and CI smoke tests (`eval/tests/`, pytest) share the same metric implementations.

Faithfulness result (M8 A3; numbers in docs/results.md):
- **Method:** the fallback is in use. `eval/judge.py --metric vn` (prompt `vn-claims-v1`) splits each answer into claims and checks each against the rebuilt retrieved context; judge `gpt-4.1-mini`, deployment `draft-mini`, not the answer model `gpt-4.1`. Reported metric: **faithful rate**, the share of judged answers with no unsupported or contradicted claim, with a 95% bootstrap CI, per group. Refusals are n/a; rows whose context cannot be rebuilt (a long provision split into chunks with the same ids) are skipped and counted.
- **Calibration** against the user's 30 human grades (`eval/data/judge-calibration.md`):

| Judge | Agreement | Cohen's kappa | Result |
|---|---|---|---|
| In-house Vietnamese claim judge (`vn-claims-v1`) | 0.800 | 0.552 | Meets the 0.80 bar with no margin |
| DeepEval `FaithfulnessMetric` | 0.733 | 0.216 | Fails: extracts ~2 claims per Vietnamese answer and counts "borderline" as faithful |

The calibration is in-sample (the prompt's rules came from the grading notes on these items) with one grader. 2 of the 6 disagreements are dates that appear only in the question, which the judge marks unsupported; on test this accounts for most group B failures in every run (E3 5 of 6, E11 11 of 14, E12 8 of 10 unfaithful B answers fail only on date claims), so group B faithfulness is a lower bound. Next judge version: treat a date restated from the question as supported.
- **G-Eval criteria:** (1) `as_of` stated is scored deterministically by regex in the judge rows, not by an LLM; (2) the more-favorable-law note is a deterministic rule (M8 A9) that fires 0 times on test, so it is not scored; (3) rule vs penalty is not scored (M8 dropped, decision 0002); (4) the disclaimer is always shown by the UI, so it is not judged per answer.
- **Cost:** calibration $0.10 (DeepEval) + $0.06 (vn judge); full scoring of B1, E3, E11, E12 on test ≈ $0.60.

### 11.6. Agent evaluation (M9a, §17)

**Benchmark v3** = v2 + **group F, multi-violation totals: 80 questions, dev 40 / test 40.**
- Generation: a script samples combinations (2–4 violations, vehicle type, dates across periods); an LLM writes natural and colloquial questions; the maintainer checks every fine against the **official text, not the database**, and computes the gold total. Gold therefore does not share a source with the tools.
- Sample fields as §11.1, plus `gold_rows` (per violation: provision id, fine min/max, points, suspension months) and `gold_total` (fine min, fine max, points by the §17.3 multiple-violation rules: fine sums; points of the highest-point violation, 0 when a violation suspends the licence, null before 2025-01-01).
- Split: dev and test draw violations from disjoint clause pools (a clause already in v2 keeps its v2 split), so no clause straddles the splits and v2 is unchanged.
- Published on HuggingFace as v3 (CC BY 4.0), after the user's OK.

**Metrics** (test split, 95% bootstrap CIs):

| Metric | Definition |
|---|---|
| Total fine accuracy | Exact match of total min, total max and total points (group F), read from the **answer text** by one deterministic parser for every path (agent and `/api/ask`): the sentence holding the largest stated amount (a total is never below a part), its amount just before as the minimum; points from that sentence, else "không trừ điểm", else a sentence about points alone, else 0 from 2025-01-01 and null before. The agent's structured total is reported beside as a diagnostic |
| Router accuracy | Groups C and F should go to the agent, A, B, D, E to the fast path |
| Evidence recall | Share of gold provisions that appear in some tool result of the agent's trace, in any order, extra calls allowed; plus vehicle type and date arguments matching the question. Diagnostic, no threshold: the outcome (total fine accuracy) is graded, not the path |
| Steps and tool errors | Tool steps per question, share of tool calls rejected for invalid arguments, budget hits; reported per model configuration |
| Consistency (dev) | pass^3: share of dev questions answered correctly in all 3 of 3 runs, beside pass@1 |
| Failure classes | Each wrong agent answer as one of: gold record not in any candidate, in candidates but not picked, wrong record data, wrong total, finish/format rejected, fallback; step 0 is the ceiling, so the gap to it is the loop's share |
| Fallback rate | Share of agent questions answered by the fast path |
| Blocked numbers | Count of `finish` calls rejected for an unreferenced amount; reported |
| Latency, cost | p50/p95 per path; tokens and USD per question per model configuration |

**Fault injection** (pytest, must all pass): LLM 429 and timeout → retry then fallback; tool exception and `not_found`; unknown tool name or arguments failing the schema; an amount with no `result_id`; step, token and time budget exceeded.

Comparisons: agent vs `/api/ask` on group F; agent vs E11 on group C; whole system vs E12 on v2. Targets: §17.7.
