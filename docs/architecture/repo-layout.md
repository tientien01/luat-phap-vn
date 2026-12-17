# Repository Layout

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 12. Repository Layout

```
.
├── SPEC.md
├── README.md
├── docker-compose.yml       # local dev: API + Postgres/pgvector
├── Dockerfile               # API image (FastAPI + ONNX models)
├── pyproject.toml           # uv project; dependency groups: ingest, eval, dev
├── uv.lock                  # committed lockfile
├── .python-version          # 3.12
├── .github/workflows/       # ci.yml, deploy-api.yml, deploy-web.yml
├── infra/                   # Bicep: Container Apps, Postgres, Static Web Apps, budget alerts
├── models/                  # ONNX export/quantize scripts (artifacts gitignored)
├── data/
│   ├── sources.yaml         # document manifest (URL, file, hash, verification source)
│   ├── raw/                 # downloaded official files (gitignored)
│   ├── processed/           # per-step ingest output (gitignored)
│   ├── manual_review/       # items failing validation (amendments, references, extractions)
│   └── reports/             # ingest coverage reports
├── src/luatgt/
│   ├── config.py
│   ├── ingest/
│   │   ├── fetch.py         # manifest-driven: verify hashes, optional re-download
│   │   ├── parse.py         # Article/Clause/Point state machine
│   │   ├── consolidate.py   # apply amendments → versions
│   │   ├── references.py
│   │   ├── extract.py       # structured violations
│   │   ├── validate.py      # invariant checks + coverage report
│   │   ├── link_rules.py    # [stretch] rule ↔ sanction linking
│   │   └── index.py         # embed + BM25 + DB load
│   ├── retrieval/
│   │   ├── query_understanding.py
│   │   ├── hybrid.py
│   │   ├── expand.py
│   │   ├── rerank.py
│   │   └── structured.py
│   ├── generation/
│   │   ├── prompts.py
│   │   ├── generate.py
│   │   └── verify.py
│   ├── llm/                 # provider abstraction (chat, stream, tool calling; Azure, vLLM)
│   ├── agent/               # M9a: tools, envelope, state-machine loop, budgets, guards (§17)
│   ├── mcp/                 # M9a: MCP server (stdio + Streamable HTTP at /mcp)
│   ├── db/                  # schema, migrations
│   └── api/                 # FastAPI app
├── web/                     # Vite + React + TS SPA
│   ├── src/
│   │   ├── api/             # generated OpenAPI types + client, SSE parser
│   │   ├── components/      # AnswerView, CitationPanel, PenaltyCard, Timeline, DatePicker
│   │   ├── pages/
│   │   └── main.tsx
│   ├── index.html
│   └── vite.config.ts
├── eval/
│   ├── data/                # LuatGT-TemporalQA
│   ├── metrics/             # custom DeepEval metrics, G-Eval criteria, number parser
│   ├── tests/               # pytest smoke eval for CI
│   ├── run_eval.py
│   └── reports/
├── serving-lab/             # Serving Lab: Kaggle notebooks, vLLM benchmark scripts, results
└── tests/
    ├── fixtures/            # real document excerpts for parser tests
    └── ...
```
