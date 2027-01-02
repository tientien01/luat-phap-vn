# LuatGT-RAG

[![CI](https://github.com/tientien01/luat-phap-vn/actions/workflows/ci.yml/badge.svg)](https://github.com/tientien01/luat-phap-vn/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Dataset on HuggingFace](https://img.shields.io/badge/dataset-LuatGT--TemporalQA-yellow)](https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA)
[![Live demo](https://img.shields.io/badge/demo-live-brightgreen)](https://lively-mushroom-0601bd800.8.azurestaticapps.net)

Temporal-aware question answering over Vietnamese road traffic law. The fine
for a violation depends on **the date it happened**, not only on the rules in
force today, and every answer cites the exact provision it uses.

![Demo: a comparison question with no date, the fine in each period, and a source](docs/media/demo.gif)

**Live demo:** https://lively-mushroom-0601bd800.8.azurestaticapps.net
(the first visit after idle takes about 30 s to wake the server).

## The problem

Vietnam replaced its traffic-fine decree on 2025-01-01 (Decree 100/2019 →
Decree 168/2024), and amendments keep changing individual clauses. Ask a
standard RAG system "I ran a red light on my motorbike in March 2024, how much
is the fine?" and it retrieves whichever text looks most similar, often the
2025 amount. The answer reads well, cites a real decree, and is wrong.

LuatGT-RAG stores every provision as **versions with a validity period** and
answers from the version in force on the question's date. It also compares
periods ("now vs before") and declines to answer when it finds no matching
provision. Questions that name several violations, or compare periods, go to a
tool-calling agent that looks up each violation and lets code, not the model,
add up the total.

## Results

Measured on the held-out test split (105 questions) of
[LuatGT-TemporalQA](https://huggingface.co/datasets/tientien123/LuatGT-TemporalQA),
a human-reviewed benchmark built for this project (v2: 316 questions; v3 adds
80 with several violations). Answer model `gpt-4.1` in all rows; 95% bootstrap confidence intervals.

| System | Fine accuracy | Citation precision | Invalid citations¹ |
|---|---|---|---|
| Closed-book LLM (no retrieval) | 0.26 [0.17, 0.37] | 0.06 | – |
| Standard RAG (512-token chunks) | 0.34 [0.24, 0.45] | 0.23 | 35.9% (51 of 142) |
| **LuatGT-RAG (served)** | **0.96 [0.92, 1.00]** | **0.81** | **0 of 143** |

¹ A cited provision that does not exist or was not in force on the question's
date. Measured on the previous served configuration (E11), which differs only
in how many candidates are reranked.

- **Several violations in one question** (v3, group F, n = 40 test): the agent
  states the right total fine and licence points for 34 of 40 questions, the
  single-pass pipeline for 6 (difference +0.70 [0.48, 0.82], misread answers
  corrected by hand). The pipeline's prompt never asks for a total, and in 11
  of the 34 the points sentence is added by code from the computed total.
- **What the agent does not improve:** cross-period questions (0.85 against
  0.92, n = 13, not significant). It costs about 4.4 times as much per
  question, and 5.7% of its runs fell back to the pipeline (target 5%).
- **Point-in-time questions:** the validity-period filter alone raises fine
  accuracy from 0.29 to 0.89 (paired +0.61 [+0.43, +0.79], n = 28).
- **Comparison questions** that name no date ("hiện nay và trước đây"):
  0.92, up from 0.62 before period comparison was added (paired +0.31
  [+0.08, +0.54], n = 13).
- **Latency on Azure** (2 vCPU, CPU-only models): warm p95 cut from 15.8 s
  to 7.7 s by reranking fewer candidates (20 questions), then to 5.9 s with a
  smaller reranker for simple questions (17 questions). The agent's p95 is
  19.1 s (11 questions).
- **Ablation:** 12 configurations, each adding one step, with paired
  bootstrap tests. Some steps did *not* help (BM25 hurt colloquial
  questions; reference expansion lowered citation precision), and the
  report says so.

Full tables, per-group results, the faithfulness judge and known limits:
**[docs/results.md](docs/results.md)**.

## How it works

```mermaid
flowchart LR
  q([Question]) --> qu["Query understanding<br/>date · vehicle · intent"]
  qu --> hr["Hybrid retrieval<br/>BM25 + dense (pgvector)<br/>versions valid on the date"]
  hr --> rr["Cross-encoder rerank<br/>(ONNX int8)"]
  rr --> gen["Answer with<br/>mandatory citations"]
  gen --> ver{"Verify citations<br/>and amounts"}
  ver -->|fail: retry once| gen
  ver -->|pass| a([Answer + sources + date applied])
  qu -->|several violations<br/>or periods| ag["Agent: tool loop<br/>look up · compare · total"]
  ag --> chk{"Check every fine<br/>against tool results"}
  chk -->|fail: send back| ag
  chk -->|pass| a
  chk -->|out of budget| hr
  qu -->|out of scope| ref([Refuse])
  rr -->|low score| ref
```

- **Ingestion:** 13 official legal documents are parsed down to
  Article / Clause / Point, amendments are applied as dated events, and each
  point becomes a versioned record `[valid_from, valid_to)` with a context
  header. Fines, licence suspensions and point deductions are extracted into
  structured violation records.
- **Retrieval:** BM25 (pyvi tokenization) and `bge-m3` dense vectors, fused
  with RRF over both the user's wording and an LLM rewrite, restricted to the
  versions valid on the question's date and to the vehicle type.
- **Generation:** the answer must cite provision IDs; a verifier checks that
  every cited ID is in the context and every amount matches the source, and
  regenerates once on failure.
- **Agent:** an own state-machine loop
  ([why not a framework](docs/decisions/0005-custom-agent-loop.md)) with
  budgets of 8 tool steps, 30k tokens and 45 s. Totals are computed by code,
  every fine in the answer must come from a tool result, and a run that cannot
  finish falls back to the pipeline.
- **MCP server:** the same tools work from any MCP client over stdio
  ([recorded session and client config](docs/mcp-demo.md)).
- **Serving on a budget:** embedder and rerankers run as int8 ONNX on CPU
  (peak RAM 5.3 GB → 2.1 GB, measured with one reranker) in a container that scales to zero.

Design details: [SPEC.md](SPEC.md) ·
[architecture](docs/architecture/overview.md) ·
[temporal model](docs/product/temporal-model.md) ·
[blog post draft](docs/blog/temporal-rag-vietnamese-traffic-law.md).

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python 3.12, FastAPI (SSE streaming), uv |
| Retrieval | PostgreSQL + pgvector, bm25s, `BAAI/bge-m3`, `lupe-multilingual-reranker-small` (pipeline), `BAAI/bge-reranker-v2-m3` (agent), ONNX Runtime (int8) |
| LLM | Azure OpenAI `gpt-4.1` (query understanding, answers, agent), `gpt-4.1-mini` (evaluation judge) |
| Agent tools | Model Context Protocol (MCP) Python SDK, stdio and Streamable HTTP |
| Frontend | React, TypeScript, Vite, Vitest, Playwright |
| Infra | Azure Container Apps, Azure Static Web Apps, Bicep, Docker, GitHub Actions (OIDC deploy, no stored cloud secret) |
| Quality | pytest (≈ 1,800 tests), ruff, mypy, Langfuse tracing, per-IP and daily rate limits |

## Run locally

Requires Python 3.12, [uv](https://docs.astral.sh/uv/), Docker, Node 24, and
Azure OpenAI credentials in `.env` (variable names in `.env.example`). The
legal corpus is not in git: download each file listed in `data/sources.yaml`
into `data/raw/`, then run the ingest steps under "Reproduce" in
[docs/results.md](docs/results.md).

```bash
uv sync
uv run --group embed --group ingest python models/export_onnx.py  # once: int8 models
uv run --group embed --group ingest python models/export_rerankers.py lupe  # once: the small reranker
docker compose up -d db                                           # DB_PORT=5434 if 5432 is taken
DATABASE_URL=postgresql://luatgt:luatgt@127.0.0.1:5432/luatgt uv run python -m luatgt.db.load
docker compose up -d --build api                                  # http://127.0.0.1:8000
cd web && npm ci && npm run dev                                   # http://localhost:5173
```

Checks: `bash scripts/check.sh` (format, ruff, pytest, mypy).

<details>
<summary>API endpoints and settings</summary>

`POST /api/ask` (`"stream": true` for server-sent events `token`, `retry`,
`done`, `error`, and `step_start` / `step_end` while the agent works), `POST /api/agent` (always the
agent), `GET /api/provisions/{id}/history`, `GET /api/violations`,
`POST /api/feedback`, `GET /api/health`.

Agent: `AZURE_OPENAI_AGENT_DEPLOYMENT` names its model deployment (unset: off),
`LUATGT_AGENT=0` switches it off. MCP over stdio:
`uv run python -m luatgt.mcp`; `/mcp` over HTTP is served only when
`LUATGT_MCP_DATABASE_URL` names a read-only role, and the live demo does not
serve it.

Optional settings: `LUATGT_RATE_PER_MINUTE` / `LUATGT_RATE_PER_DAY` (per-IP
limit on `/api/ask`, default 10 and 40), `LUATGT_ASK_PER_DAY_TOTAL` (units per
UTC day across all clients, default 100, an agent ask takes 4; raise it on days the link is shared),
`LUATGT_CORS_ORIGINS` (comma-separated web origins, no `*`),
`LUATGT_TRUSTED_PROXY=1` (client IP from the last `X-Forwarded-For` hop,
behind Azure ingress only), `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`,
`LANGFUSE_BASE_URL` (tracing and feedback scores; off without keys),
`LUATGT_MAX_CONCURRENT_ASKS` (default 4; more get 503). Restart the API after
reloading the DB.

Deployment runbook: [infra/README.md](infra/README.md). Web app:
[web/README.md](web/README.md).

</details>

## Limitations

- Covers road traffic fines and rules from 13 documents. It is a research
  demo, not legal advice.
- The test split is small (13 to 35 questions per fine group), so many
  differences between the stronger configurations are not significant.
- The faithfulness judge agrees with human grades only moderately
  (Cohen's kappa 0.55), so its scores are indicative.
- Azure OpenAI at temperature 0 is not deterministic: rerunning a
  configuration moved group scores by up to ±0.04.

## License

Code: [MIT](LICENSE). Benchmark dataset: CC BY 4.0. The legal texts are public
Vietnamese government documents.
