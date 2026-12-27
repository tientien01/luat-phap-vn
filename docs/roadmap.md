# Roadmap

> Part of [SPEC](../SPEC.md). Section numbers (§) are global across the spec.

## 13. Milestones

| # | Timeline | Scope | Done when |
|---|---|---|---|
| M1 | Week 1 | Manually download ~10 documents from official sources into `data/sources.yaml`; verify document list & effective dates; Article/Clause/Point parser | 100% of Decree 168/2024 Articles parsed correctly (fixture tests) |
| M2 | Week 2 | Consolidate Decree 100 + 123; versions table; references; validation + coverage report | Consolidated text of one Article retrievable at 3 different dates; coverage report generated; spot-check precision recorded |
| M3 | Week 3 | Eval set v1 (≥150 questions, dev/test split, ≥20% colloquial) + baselines B0, B1 | Baseline numbers with CIs available, before any improvement |
| M4 | Week 4 | Hybrid + temporal filter + reference expansion + rerank (E1–E5) | Ablation table E1–E5 |
| M5 | Week 5 | Structured extraction + citation verification (E6–E7); API | Fine Accuracy measured; `/api/ask` works end-to-end |
| M6 | Week 6 | React SPA, ONNX int8 models, Docker, Langfuse; Bicep + GitHub Actions deploy to Azure | Public Static Web Apps URL live; budget alerts active; cold start measured |
| M7 | Week 7 | Full eval set (300), HuggingFace release, README + demo GIF, technical blog post | Dataset public; README has results table |
| M8 | Stretch | Rule–sanction linking for ~50 common behaviors (§5.5) | Dropped 2026-12-09 (decision 0002); its Track A backlog shipped in PR #31 and #32 |
| M9a | ~8 weeks | Agent (own loop, 6 tools) for multi-violation and cross-period questions, router in `/api/ask`, MCP server, benchmark v3 group F, SPA agent view (§17) | §17.7 targets met, or the miss reported with numbers; per-stage latency breakdown on Azure recorded |
| M9b | After M9a | Multi-turn follow-ups and clarifying questions (§17.8) | Specified after M9a results |
| M10 | ~3–4 weeks, gated | Smaller reranker. **Starts only if rerank is ≥ 30% of p95** in the M9a breakdown, else re-planned. Baselines without training: bge-reranker-v2-m3, PhoRanker (word segmentation time included), mMiniLM. Distill bge-reranker-v2-m3 into a small cross-encoder with MarginMSE on LLM-generated questions per provision, hard negatives = same behavior with another vehicle type or point, false-negative filter, near-duplicates of test questions removed; Colab/Kaggle | Beats the best off-the-shelf baseline on accuracy vs latency, accuracy non-inferior to E12 (§11.4), rerank latency −50%; otherwise adopt the best off-the-shelf model and report. Model and card on HuggingFace |
| SL | ~3 weeks | LLM Serving Lab (`serving-lab/`): Qwen3-8B on vLLM, Kaggle 2×T4, after a 1-day smoke gate (loads, tool calls parse, 10 Vietnamese samples; Qwen3.5-9B optional). Configurations FP16 (tensor parallel 2), AWQ int4, GPTQ int4, 3 runs each; vLLM provider in `src/luatgt/llm`, eval only, not served | TTFT, TPOT, throughput at concurrency 1/4/16 with fixed warm-up; Fine Accuracy (v2, v3), agent tool-call accuracy; cost per correct answer (cloud GPU price as a stated assumption); non-inferiority −5 points vs gpt-4.1-mini decided as pre-registered. Out: FP8, SGLang, load testing |

## 14. Risks & Mitigations

| Risk | Severity | Mitigation |
|---|---|---|
| Amendment parsing errors | High | Regex for common patterns + manual review queue + real-fixture tests |
| Wrong effective dates/document numbers | High | Cross-check vbpl.vn; record verification source in `documents` |
| Source access / terms-of-use issues | Low | v1 uses manual download from official government sources only; no third-party legal sites; raw files + hashes kept in manifest |
| Eval labeling is time-consuming | Medium | LLM drafts + human review; start with 150 questions |
| Hallucinated numbers | High | Structured lookup + numeric verification |
| Users treat it as legal advice | Medium | Persistent disclaimer, cautious wording, always show sources |
| LLM cost when public | Low–Med | Per-IP rate limit, cache repeated questions, cheap model for query understanding |
| Azure credit exhausted / subscription disabled | Medium | Budget alerts, scale to zero, Bicep to recreate stack, local Docker Compose fallback for demos |
| Cold start (20–60 s) hurts first impression | Low | Accepted trade-off; "waking up" UI state; warm up (`minReplicas=1`) before demos |
| ONNX int8 degrades retrieval quality | Low–Med | Measure fp32 vs int8 on eval set; report in ablation |
| Model/region unavailable on student subscription | Low | `llm/` abstraction; pick another region or model |
| Agent slower and costlier than the fast path | Medium | Router sends only groups C/F-type questions; budget 8 steps / 30k tokens / 45 s; fallback to the fast path |
| Public `/mcp` endpoint abused | Medium | Read-only DB role, Origin check, per-IP rate limit, bounded arguments, shared rerank semaphore |
| M10 premise wrong (rerank not the bottleneck) | Medium | Gate M10 on the M9a per-stage latency breakdown |
| Quantized open model breaks tool calls or Vietnamese | Medium | Serving Lab smoke gate before any eval run; Qwen3-8B before newer architectures |

## 15. Open Questions
1. Include guidance Circulars (e.g. penalty procedures, driver training/testing) in v1 or defer to v2?
2. ~~Support multi-turn follow-ups ("what about cars?") in v1?~~ Answered 2026-12-17: not in v1 or M9a; M9b (§17.8).
3. Which Azure OpenAI models (small vs strong) are available in the chosen region? Compare against one open-weight model from Foundry?
4. ~~License for the published benchmark and redistribution of verbatim legal text.~~ Answered 2026-12-07 (M7 #1): CC BY 4.0 for questions, answers and annotations; the dataset card states that quoted legal text is official state text, not protected by copyright (Law on Intellectual Property, Art. 15).

5. Show the "usual fine" within a range, under the rule in force on the violation date (Law 15/2012, possibly changed by Law 88/2025)? Backlog after M9a; M9a step 2 records the rule found in the corpus.

## 16. Target CV Bullets (numbers from the M7 v2 test runs; *M* from Azure Cost Management, M8 A7b)
- Built a temporal-aware RAG system for Vietnamese traffic law that answers **as of the violation date**, consolidating 13 legal documents and amendments into versioned provisions.
- Improved fine-amount accuracy on time-sensitive questions from 29% (naive RAG) to 89% with the date filter and 93% for the full system (point-in-time questions, v2 test) via temporal filtering, structure-aware chunking, hybrid retrieval and reranking.
- Cut invalid citations (no such provision, or not in force on the violation date) from 36% with naive RAG to 0 of 143 (v2 test) through provision-level, structure-aware chunks, and added citation and numeric verification; released **LuatGT-TemporalQA** (316 questions) on HuggingFace.
- Shipped on Azure (Container Apps, PostgreSQL/pgvector, Static Web Apps, Azure OpenAI) with Bicep IaC and GitHub Actions CI/CD; FastAPI backend with ONNX int8 models, React frontend; traced with Langfuse (warm p95 latency 7.7 s, about $0.006/query in tokens, ~$*M*/month).

*M*: Azure Cost Management, 2026-12-01 to 2026-12-08: $18.18, mostly Azure AI Foundry (OpenAI tokens) and dominated by that week's eval runs, so it is an upper bound for that week, not a steady-state serving cost. A serving-only month is not measured yet.
