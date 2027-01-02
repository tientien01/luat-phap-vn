# Tech Stack & Deployment

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 8. Tech Stack & Deployment

### 8.1. Backend & ML

| Component | Choice | Rationale |
|---|---|---|
| Language | Python 3.12 (pinned via `.python-version`) | NLP/IR ecosystem |
| Env & packages | **uv** (`pyproject.toml` + `uv.lock`) | Fast, reproducible, lockfile-based; manages Python version too (§8.6) |
| API | FastAPI, SSE streaming | Lightweight, async, typed; OpenAPI schema feeds frontend types |
| DB | PostgreSQL 16 + pgvector | One DB for temporal metadata, relations and vectors |
| BM25 | `bm25s` + `pyvi` (word segmentation) | Small corpus (a few thousand chunks), in-memory suffices |
| Embedding | `BAAI/bge-m3` (1024-dim), served as **ONNX int8** | Multilingual, good on Vietnamese; int8 cuts RAM ~2GB → ~0.6GB for CPU serving. Compare with 1–2 Vietnamese models |
| Reranker | Fast path: `syntriq/lupe-multilingual-reranker-small`; agent and `/mcp`: `BAAI/bge-reranker-v2-m3`; both served as **ONNX int8** | Multilingual cross-encoders; the small one is about 3 times faster, the agent keeps bge until more evidence (decision 0007). Rerank top 10 (agent 20) only to bound CPU latency |
| LLM | **Azure OpenAI via Microsoft Foundry**, behind `llm/` abstraction | Billed to Azure credit. Small/cheap chat model for query understanding; stronger chat model for generation. Exact models chosen from what the subscription/region offers |
| Observability | **Langfuse Cloud** (Hobby, free) | Self-hosted Langfuse v3 needs ClickHouse + Redis; too heavy for the budget |
| Eval | **DeepEval** as harness (custom metrics + G-Eval + pytest-style tests); telemetry disabled, no Confident AI cloud upload | One framework for deterministic and LLM-judged metrics; reasons per score; native CI fit (see §11.5) |
| Local dev | Docker Compose (API + Postgres/pgvector) | Mirrors production |

**Embedding consistency:** corpus embeddings are computed offline with the **same ONNX int8 model** used at query time (or fp32 drift is measured on the eval set and documented).

### 8.2. Frontend (React family)

| Need | Choice |
|---|---|
| Build | **Vite + React + TypeScript** (SPA; no SSR/SEO needed) |
| Data fetching | TanStack Query |
| Streaming | `fetch` + `ReadableStream` SSE parser (`EventSource` cannot send POST bodies) |
| UI | Tailwind CSS; shadcn/ui optional (user decision 2026-12-07: the citation panel is a plain bottom sheet on small screens) |
| Answer rendering | `react-markdown` with a custom renderer turning `[n]` into clickable citations |
| Timeline | Recharts or plain CSS timeline |
| API types | Generated from FastAPI OpenAPI via `openapi-typescript` |
| Tests | Vitest + Testing Library; Playwright for one main E2E flow |
| Hosting | Azure Static Web Apps (Free) |

Backend enables CORS for the Static Web Apps domain only.

### 8.3. Azure deployment

```mermaid
flowchart LR
  user(["User"])
  subgraph azure["Azure"]
    swa["Azure Static Web Apps (Free)<br/>React SPA"]
    aca["Azure Container Apps (Consumption)<br/>FastAPI + ONNX models (~2 vCPU / 4 GiB)<br/>minReplicas = 0 (scale to zero)"]
    pg[("Azure Database for PostgreSQL<br/>Flexible Server (B1ms) + pgvector")]
    aoai["Azure OpenAI (Microsoft Foundry)"]
  end
  langfuse["Langfuse Cloud"]
  gha["GitHub Actions"]
  ghcr["GHCR"]
  ingest["Ingestion (offline)<br/>local machine / Kaggle GPU"]

  user --> swa
  user --> aca
  aca --> pg
  aca --> aoai
  aca --> langfuse
  gha -->|build image| ghcr
  ghcr -->|"deploy (OIDC federated credentials,<br/>no stored secrets)"| aca
  ingest -->|writes directly| pg
```

- Secrets: Container Apps secrets (Key Vault optional)
- IaC: Bicep (`infra/`)

Decisions:
- **Scale to zero accepted:** first request after idle has a **20–60 s cold start** (container + model load). Before demos/interviews, temporarily set `minReplicas=1`, then revert.
- Frontend shows a "waking up the server…" state when `/api/health` is slow, instead of a silent spinner.
- **Postgres:** enable `vector` via the `azure.extensions` server parameter. B1ms is expected to be in the 12-month free services (verify in Portal → Free services).
- **Registry:** GHCR (free) instead of Azure Container Registry (~$5/month).
- **Region:** prefer Southeast Asia (Singapore) for latency to Vietnam; fall back to a region allowed by the student subscription policy. Azure OpenAI model availability also depends on region.
- All resources live in one resource group with tags `project=luatgt`, `env=prod`.

### 8.4. Budget & cost guardrails
Credit: Azure for Students, $100 / 12 months (subscription is disabled, not charged, when exhausted).

| Service | Expected cost (verify with Azure Pricing Calculator) |
|---|---|
| Static Web Apps Free | $0 |
| PostgreSQL B1ms | ~$0 within 12-month free services (watch storage/backup overage) |
| Container Apps, scale to zero | ~$0–5/month (within monthly free grant at CV-project traffic) |
| Azure OpenAI | Usage-based; target < $5/month via cheap model for query understanding, answer cache, per-IP rate limit |

Mandatory guardrails:
1. Budget alerts at $10 / $25 / $50 (Cost Management).
2. Never leave `minReplicas=1` on permanently.
3. Any VM used for batch jobs has auto-shutdown enabled.
4. Everything reproducible from Bicep, so the stack can be recreated in a new subscription when credit renews.
5. All clients together get 100 units a day: a fast ask takes 1, an agent ask 4 (it costs about 4.4 times as much). Per IP, each ask counts once: 10 a minute, 40 a day (20 until 2026-12-27; the shared 100 units still cap the cost). (Q12 A, 2026-12-25)

### 8.5. CI/CD
- PR: lint (ruff, eslint), unit tests (pytest, Vitest), Playwright e2e on the built SPA against a mocked API (`web/e2e/mockApi.ts`, M8 A5), parser coverage gate (§5.4), small smoke eval (~20 questions via DeepEval pytest, no-regression threshold).
- `main`: build & push image → deploy Container Apps; build SPA → deploy Static Web Apps.
- Python jobs use `astral-sh/setup-uv` with cache, then `uv sync --frozen`; all commands run via `uv run`.

### 8.6. Python environment (uv)
- Single `pyproject.toml` at repo root; `uv.lock` committed; `.python-version` pins the interpreter (uv installs it).
- **Dependency groups** keep heavy, offline-only packages out of the production image:

| Group | Contents | Used by |
|---|---|---|
| (default) | fastapi, uvicorn, psycopg, pgvector, onnxruntime, tokenizers, bm25s, pyvi, openai (Azure), langfuse | API runtime |
| `ingest` | python-docx / pdf parsing, pyyaml, torch, transformers, optimum (ONNX export + int8 quantization) | Offline ingestion, `models/` scripts |
| `eval` | deepeval, numpy/scipy (bootstrap CIs), pandas | `eval/` |
| `dev` | pytest, ruff, mypy, pre-commit | Local dev, CI |

- Commands: `uv sync` (runtime + dev), `uv sync --group ingest`, `uv sync --group eval`; `uv run pytest`, `uv run uvicorn luatgt.api.main:app --reload`, `uv run python eval/run_eval.py ...`.
- **Docker:** multi-stage build; copy the `uv` binary from the official uv image, `uv sync --frozen --no-dev` (default group only, so no torch in the runtime image), then run from the project `.venv`. Keeps the image small, which directly reduces cold start (§8.3).
- Adding a dependency: `uv add <pkg>` / `uv add --group <group> <pkg>`; never `pip install` into the env.
