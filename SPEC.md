# SPEC — Temporal-aware Vietnamese Traffic Law RAG

> Working name: **LuatGT-RAG**
> Status: Draft v0.40 · Updated: 2027-01-02
> Changelog v0.40: the fast path reranks with a smaller model, the agent and `/mcp` keep bge; chosen by the user after the M10 test run, not by its rule (§8.1, §11.3, decision 0007).
> Changelog v0.39: no points are deducted from a rider without a licence; a Clause that fines a listed act "mà gây tai nạn giao thông" replaces that act's own fine and points and is never added to it (§17.3).
> Changelog v0.38: one IP gets 40 asks a day instead of 20; the 100 daily units shared by all clients do not change, so neither does the worst-case cost (§8.4).
> Changelog v0.37: comparisons over time on the agent path: without a date in the question `resolve_date` returns the whole corpus range and each decree's first day; code adds the same-worded versions of an accepted row, sends back rows that do not match the act, asks once about a period left out, and says in the answer which period is still not covered (§17.3).
> Changelog v0.36: a row's short name is the model's label, every other row value the record's; other sanctions (confiscation, forced repair) show as a line under the table and verbatim in the source panel; the user's tone holds on the agent path only, the fast path stays neutral (§9, §10, §17.6, US-10 AC1).
> Changelog v0.35: UI redesign from the user interview: the app is shown as "Rành Luật"; answers are prose plus a table or list instead of penalty cards and a timeline, in the user's tone; the applied date shows only for another time than today; the disclaimer drops the data date; Recent keeps whole conversations in the browser; one status line instead of an open steps list; no verification badge and no highlighted amounts, each row cites instead (§9, §10, §17.6, US-01 AC2, US-02 AC2, US-06 AC3, US-10 AC2).
> Changelog v0.34: an agent ask takes 4 of the 100 daily units shared by all clients, and still 1 of the per-IP asks (§8.4).
> Changelog v0.33: the agent runs on gpt-4.1, chosen on v3 test by the §11.4 rule (§17.4).
> Changelog v0.32: an agent answer that states the total fine of several violations also states the total points deducted; code adds the sentence when the model leaves it out (§17.3).
> Changelog v0.31: `compare_periods` is MCP-only; the agent keeps agent-v4 without it, since it answered group C worse with the tool (§17.3).
> Changelog v0.30: new agent and MCP tool `compare_periods`: one call returns each period's candidate violation records for a behavior, so cross-period questions fit the 8-step budget (§17.3, §17.5).
> Changelog v0.29: the agent's 30k token budget counts uncached prompt plus completion tokens, not cached prompt tokens (§17.4).
> Changelog v0.28: the total is read from the sentence with the largest amount, not the last "tổng" sentence (that rule misread 4 of 40 correct dev answers); points may come from a sentence about points alone (§11.6).
> Changelog v0.27: total fine accuracy reads the total from the answer text with one parser for the agent and `/api/ask`; the agent's structured total is a diagnostic (§11.6).
> Changelog v0.26: paired bootstrap comparisons resample clusters of questions that share a gold provision; the per-question CI is reported beside it; test still runs once per configuration (§11.4).
> Changelog v0.25: the router adds one intent, `multi_violation`; cross-period questions keep the existing `compare_over_time` intent, which now also routes to the agent (§17.2, §9).
> Changelog v0.24: MCP `verify_answer` takes the answer plus the result and provision ids it relied on and rebuilds that context statelessly; a busy rerank returns a tool error (`isError`) with a retry hint instead of HTTP 503 (§17.5).
> Changelog v0.23: `lookup_violation` takes 1–4 behavior texts and a `response_format` (§17.3); step 0 runs on every C and F dev question with an oracle pick among candidates, ranking (Hit@1, Recall@5, MRR) and group E negatives reported beside it (§17.3); tool-call accuracy becomes evidence recall, plus steps and tool errors, pass^3 on dev and failure classes (§11.6); agent vs `/api/ask` judged by the paired bootstrap difference CI, not by non-overlapping CIs (§17.7).
> Changelog v0.22: total points for several violations follow the corpus rules, not a sum: the highest-point violation only, none when a violation suspends the licence, null before 2025 (§17.3, US-10 AC1); group F gold fields and disjoint dev/test clause pools (§11.6).
> Changelog v0.21: M9a agent + MCP server for multi-violation and cross-period questions (§17, US-10, US-11); router in `/api/ask`, `/api/agent`, `/mcp` (§9); agent-path p95 ≤ 30 s (§1.5); benchmark v3 adds group F, 80 multi-violation questions (§11.6); configuration choice by a pre-registered non-inferiority margin (§11.4); roadmap adds M9a, M9b, M10 and the Serving Lab (§13); the index below replaces a placeholder left by the v0.6 split.
> Changelog v0.20: M8 rule–sanction linking (§5.5, US-09, E4b) is dropped: the eval set has no question that needs both a law and a decree, and group D law citations are near ceiling (decision 0002).
> Changelog v0.19: Faithfulness uses the §11.5 fallback, an in-house Vietnamese claim-level judge (DeepEval's metric failed calibration); reported as faithful rate; G-Eval `as_of` is a regex check, the favorable-law note and disclaimer are not judged per answer, rule vs penalty moves to M8 Track B (§11.5).
> Changelog v0.18: E12 uses answer prompt answer-v2 (applied-date line for past single-day questions; test unchanged, §11.3); the more-favorable-law note (§4.4, US-02 AC3) is a deterministic rule that fires 0 times on the benchmark; CI runs Playwright e2e against a mocked API (§8.5); *M* from Cost Management (§16).
> Changelog v0.17: E12 reranks only the top 10 fused candidates and is the served configuration (§11.3; latency §1.5).
> Changelog v0.16: E11, a comparison question with no date covers the whole corpus range, is the served configuration (§11.3, US-03 AC3); group C Fine Accuracy accepts reverse order and dated older periods (§11.2).
> Changelog v0.15: E10 reranks against the understood rewrite and is the served configuration (§11.3); benchmark license CC BY 4.0 (§15 Q4).
> Changelog v0.14: shadcn/ui becomes optional; the citation panel is a plain Tailwind bottom sheet on small screens (§8.2).
> Changelog v0.13: UI drops the date picker; the date comes from the question and each answer shows the date applied; questions stack as a thread of independent answers with a browser-only "Recent" list (§10, US-02 AC2, §8.2).
> Changelog v0.12: citation precision counts unparseable citation attempts as wrong (§11.2); configurations are compared with B1 by a paired bootstrap difference CI (§11.4).
> Changelog v0.11: Law 88/2025/QH15 joins the corpus (amends 15/2012 from 2025-07-01, confirmed by its Art. 2(1)); the other laws amending 15/2012 named in its preamble stay out of v1 scope (§3.1).
> Changelog v0.10: an official VBHN missing from every official portal (03/VBHN-BGTVT for Decree 100/2019) may come from thuvienphapluat.vn, used locally as a cross-check oracle only, never committed (§3.2).
> Changelog v0.9: staged-dates table adds Law 36/2024 Art. 88(2) (cl. 3 Art. 10 from 2026-01-01), found by the M2 effective-date parser; Decree 336/2025 joins the manifest as an amendments-only source for its Art. 25 repeals (§3.1).
> Changelog v0.8: corpus validity verified; adds Law 118/2025 (amends 35/2024, 36/2024); provision-level staged effective dates and document relations tables; Decree 336/2025 confirmed not to amend 168/2024 (§3.1); official ministry portals allowed as a declared fallback source (§3.2).
> Changelog v0.7: corpus adds Decree 238/2026 (amends 168/2024); Decree 100/2019 end-of-validity events (Decrees 336/2025, 81/2026); VBHN for cross-check only; manifest entries list one file per part (§3).
> Changelog v0.6: split §2–§16 into files under `docs/`; this file is now the index (content unchanged).
> Changelog v0.5: user stories with acceptance criteria (§2); measurable targets incl. non-functional (§1.5); unspecified vehicle type → list all vehicle types.
> Changelog v0.4: Python environment and dependencies managed with uv (§8.6).
> Changelog v0.3: parser validation & coverage reporting (v1, §5.4); rule–sanction linking between laws and penalty decrees (stretch, §5.5); evaluation methodology: dev/test split, bootstrap CIs, judge calibration, colloquial subset, run reproducibility (§11.4); eval framework RAGAS → DeepEval (§11.5).
> Changelog v0.2: frontend → Vite + React SPA; infrastructure → Azure (Azure for Students); LLM → Azure OpenAI via Microsoft Foundry; models served as ONNX int8; v1 data acquired by manual download from official sources (no crawler, no third-party legal sites).

---

## 1. Overview

### 1.1. Problem
Vietnamese road traffic law **changes frequently**. The administrative-penalty decree alone has been replaced 3 times in ~10 years. Consequences:

- Existing search tools and chatbots often **answer using expired documents** (e.g. citing Decree 100/2019 fines after Decree 168/2024 replaced it).
- The applicable fine depends on the **date the violation was committed**, not the date of the question. "I was fined for running a red light in June 2024, how much?" must be answered with the rules in force at that time.
- A complete penalty is scattered across clauses: fine amount (one clause), additional penalties such as license suspension (another clause), driver's license point deduction (yet another). Naive chunking breaks these links.
- LLMs tend to **hallucinate Article/Clause numbers** and fine amounts.

### 1.2. Solution
An end-to-end RAG system specialized in **road traffic administrative penalties**, built on three differentiating pillars:

1. **Temporal retrieval:** every content unit has a validity interval; queries are answered **as of a specific date** (default: today, or the date stated in the question).
2. **Structured extraction + citation verification:** violations are extracted into structured records (vehicle type, behavior, fine range, additional penalties, points deducted). Every citation in an answer is verified automatically.
3. **Open benchmark:** a time-labeled evaluation set published on HuggingFace.

### 1.3. Goals
- G1. Answer fines correctly **as of the violation date**, citing down to Point/Clause/Article/Document.
- G2. Compare rules across periods ("how has the fine changed over the years?").
- G3. Measurable: eval set, ablation table, before/after numbers for each improvement.
- G4. Public deployment on Azure (near-zero cost within the Azure for Students credit), with observability and user feedback collection.

### 1.4. Non-goals
- No official legal advice; not a substitute for lawyers or authorities.
- No rail, waterway or aviation (possible later extension).
- No administrative procedures (vehicle registration, license renewal...) in v1, except license point deduction/restoration.
- No case law or criminal judgments.

### 1.5. Targets
Initial targets, measured on the **test split** (§11.4). They are provisional: revisit after the M3 baseline and adjust based on real results, recording any change in the changelog.

| Area | Metric | Target |
|---|---|---|
| Temporal correctness | Fine Accuracy, group B | ≥ 90% |
| Citations | Citation Precision (all groups) | ≥ 95% |
| Refusal | Refusal Recall, group E | ≥ 90% |
| Latency | p95, warm instance (fast path, `/api/ask`) | ≤ 8 s |
| Latency | p95, agent path (§17, M9a) | ≤ 30 s |
| Cold start | First response after scale-to-zero | ≤ 60 s |
| Cost | Total Azure + LLM spend | ≤ $10 / month |
| Accessibility | Core flow (ask, read answer, open citation) | Keyboard-operable; WCAG 2.2 AA contrast |

## Index

| § | Topic | File |
|---|---|---|
| 1 | Overview, goals, targets | this file |
| 2 | User stories & acceptance criteria | [docs/product/user-stories.md](docs/product/user-stories.md) |
| 3 | Corpus scope | [docs/product/corpus.md](docs/product/corpus.md) |
| 4 | Temporal model | [docs/product/temporal-model.md](docs/product/temporal-model.md) |
| 5 | Document structure & chunking | [docs/product/chunking.md](docs/product/chunking.md) |
| 6 | Database schema | [docs/architecture/data-model.md](docs/architecture/data-model.md) |
| 7 | Architecture | [docs/architecture/overview.md](docs/architecture/overview.md) |
| 8 | Tech stack & deployment | [docs/architecture/stack-deployment.md](docs/architecture/stack-deployment.md) |
| 9–10 | API & UI | [docs/product/api-ui.md](docs/product/api-ui.md) |
| 11 | Evaluation | [docs/product/evaluation.md](docs/product/evaluation.md) |
| 12 | Repository layout | [docs/architecture/repo-layout.md](docs/architecture/repo-layout.md) |
| 13–16 | Milestones, risks, open questions, CV bullets | [docs/roadmap.md](docs/roadmap.md) |
| 17 | Agent & MCP (M9a) | [docs/product/agent.md](docs/product/agent.md) |
