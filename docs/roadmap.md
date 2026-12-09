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

## 15. Open Questions
1. Include guidance Circulars (e.g. penalty procedures, driver training/testing) in v1 or defer to v2?
2. Support multi-turn follow-ups ("what about cars?") in v1?
3. Which Azure OpenAI models (small vs strong) are available in the chosen region? Compare against one open-weight model from Foundry?
4. ~~License for the published benchmark and redistribution of verbatim legal text.~~ Answered 2026-12-07 (M7 #1): CC BY 4.0 for questions, answers and annotations; the dataset card states that quoted legal text is official state text, not protected by copyright (Law on Intellectual Property, Art. 15).

## 16. Target CV Bullets (numbers from the M7 v2 test runs; *M* from Azure Cost Management, M8 A7b)
- Built a temporal-aware RAG system for Vietnamese traffic law that answers **as of the violation date**, consolidating 13 legal documents and amendments into versioned provisions.
- Improved fine-amount accuracy on time-sensitive questions from 29% (naive RAG) to 89% with the date filter and 93% for the full system (point-in-time questions, v2 test) via temporal filtering, structure-aware chunking, hybrid retrieval and reranking.
- Cut invalid citations (no such provision, or not in force on the violation date) from 36% with naive RAG to 0 of 143 (v2 test) through provision-level, structure-aware chunks, and added citation and numeric verification; released **LuatGT-TemporalQA** (316 questions) on HuggingFace.
- Shipped on Azure (Container Apps, PostgreSQL/pgvector, Static Web Apps, Azure OpenAI) with Bicep IaC and GitHub Actions CI/CD; FastAPI backend with ONNX int8 models, React frontend; traced with Langfuse (warm p95 latency 7.7 s, about $0.006/query in tokens, ~$*M*/month).

*M*: Azure Cost Management, 2026-12-01 to 2026-12-08: $18.18, mostly Azure AI Foundry (OpenAI tokens) and dominated by that week's eval runs, so it is an upper bound for that week, not a steady-state serving cost. A serving-only month is not measured yet.
