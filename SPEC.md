# SPEC — Temporal-aware Vietnamese Traffic Law RAG

> Working name: **LuatGT-RAG**
> Status: Draft v0.5 · Updated: 2026-11-29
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
| Latency | p95, warm instance | ≤ 8 s |
| Cold start | First response after scale-to-zero | ≤ 60 s |
| Cost | Total Azure + LLM spend | ≤ $10 / month |
| Accessibility | Core flow (ask, read answer, open citation) | Keyboard-operable; WCAG 2.2 AA contrast |

---

## 2. User Stories & Acceptance Criteria

Priority: **Must** (v1 release blocker) · **Should** (v1 if time allows) · **Could** (stretch).
Each story lists how it is verified (eval group, §11; or test type).

### US-01 (Must) — Current fine lookup
As a **driver**, I want to know the current penalty for a behavior, so that I understand the consequences before or after a violation.
- **AC1** Given "xe máy vượt đèn đỏ phạt bao nhiêu?" with no date, when I ask, then `as_of_used` = today and the answer shows fine range, additional penalties, and points deducted, each with a citation to a provision valid today.
- **AC2** Given a question with **no vehicle type**, then the answer lists the penalty for **every vehicle type** that has a matching provision (one penalty card per type), instead of asking back.
- **AC3** Given a behavior matching several points (e.g. with vs without causing an accident), then all matching variants are listed with their conditions.
- **AC4** Every number shown (VND, months, points) equals the structured record of the cited provision.
- Verified by: group A; Fine Accuracy, Citation P/R.

### US-02 (Must) — Point-in-time fine lookup
As a **person cited in the past**, I want the penalty that applied on my violation date, so that I know what actually applies to me.
- **AC1** Given "ô tô vượt đèn đỏ tháng 3/2021", then `as_of_used` falls in 2021-03 and all citations come only from provisions valid at `as_of_used`.
- **AC2** Given a relative or vague date ("năm ngoái", "hồi Tết"), then the resolved date is shown in the date picker and the user can change it; changing it re-runs the query.
- **AC3** Given current rules are lighter than at `as_of_used`, then the more-favorable-law note (§4.4) is shown.
- **AC4** Given `as_of` earlier than the earliest corpus date, or in the future, then the system says the date is outside the supported range and cites nothing.
- Verified by: group B; Fine Accuracy, Temporal Precision.

### US-03 (Should) — Change over time
As a **curious user**, I want to see how a penalty changed across periods, so that I understand the trend.
- **AC1** Given "mức phạt vượt đèn đỏ xe máy thay đổi thế nào từ 2016?", then a timeline lists each period (document, validity interval, fine range) in chronological order, with no gaps or overlaps.
- **AC2** Periods with unchanged penalties are merged or marked "unchanged".
- Verified by: group C; Fine Accuracy per period, Temporal Precision.

### US-04 (Must) — Rules and license points
As a **driver**, I want answers about traffic rules and license point deduction/restoration, so that I understand obligations beyond fines.
- **AC1** Given a rule question ("bằng lái bị trừ hết điểm thì sao?"), then the answer cites the relevant law/decree provisions valid at `as_of_used`.
- **AC2** Answers never state a number or condition that is not in the cited provisions (faithfulness).
- Verified by: group D; Citation P/R, Faithfulness.

### US-05 (Must) — Refusal
As **any user**, I want the system to say when it does not know, so that I am not misled.
- **AC1** Given an off-domain question ("thủ tục ly hôn?"), then the system refuses politely and suggests the supported scope.
- **AC2** Given an in-domain false premise (a behavior with no provision), then the system answers "no matching provision found" and invents no penalty.
- **AC3** No citation is shown with a refusal.
- Verified by: group E; Refusal P/R.

### US-06 (Must) — Verifiable citations
As **any user**, I want to open the exact legal text behind each claim, so that I can check it myself.
- **AC1** Each citation `[n]` opens a panel with the verbatim provision text, document title, Article/Clause/Point path, and validity interval.
- **AC2** Citations that fail verification (§7.2 step 6) are never shown as verified; the answer is flagged "low confidence".
- **AC3** A disclaimer ("for reference only, not legal advice; data updated as of …") is always visible.
- Verified by: Citation Precision; Playwright E2E test.

### US-07 (Should) — Feedback
As **any user**, I want to rate an answer, so that the maintainer can find failures.
- **AC1** 👍/👎 with optional comment is stored with the `trace_id` and visible in Langfuse.
- Verified by: API test.

### US-08 (Should) — Cold start transparency
As **any user**, I want to know the server is waking up, so that I do not think the app is broken.
- **AC1** When `/api/health` does not respond within 3 s, the UI shows a "waking up the server…" state until it responds or 60 s pass, then shows a retry option.
- Verified by: manual test after scale-to-zero; cold start target (§1.5).

### US-09 (Could, stretch) — Rule + penalty in one answer
As a **driver**, I want both the rule and the penalty for breaking it, so that I get a complete answer.
- **AC1** Given a question that needs both, the answer has a **Rule** section [law citation] and a **Penalty** section [decree citation], both valid at `as_of_used`, using only verified links (§5.5).
- Verified by: group D dual-citation subset; ablation E4b.

---

## 3. Corpus Scope

### 3.1. Core documents for v1

> ⚠️ All document numbers and effective dates below **must be verified against vbpl.vn** during data collection (milestone M1). Also check for amending documents issued after 2024.

| Document | Role | Validity (to verify) |
|---|---|---|
| Decree 46/2016/NĐ-CP | Road & rail traffic administrative penalties | 2016-08-01 → 2019-12-31 |
| Decree 100/2019/NĐ-CP | Replaces Decree 46/2016 | 2020-01-01 → 2024-12-31 (road part) |
| Decree 123/2021/NĐ-CP | Amends Decree 100/2019 (and others) | 2022-01-01 → |
| Decree 168/2024/NĐ-CP | Road traffic order & safety penalties; license point deduction/restoration | 2025-01-01 → |
| Road Traffic Law 2008 (23/2008/QH12) | Original law (traffic rules) | 2009-07-01 → 2024-12-31 |
| Law on Road Traffic Order and Safety 2024 (36/2024/QH15) | Replaces most of the 2008 law | 2025-01-01 → |
| Road Law 2024 (35/2024/QH15) | Infrastructure, road management | 2025-01-01 → |
| Law on Handling Administrative Violations 2012 (+ 2020 amendment) | Penalty principles, statute of limitations | — |

### 3.2. Data sources & acquisition

**Legal basis:** legal normative documents (văn bản quy phạm pháp luật) are excluded from copyright protection under the Law on Intellectual Property (Article 15 — verify exact clause). Site access rules (robots.txt, terms of use) are a separate concern and are respected regardless.

**v1 acquisition: manual download, no crawler.** The v1 corpus is ~10 documents, so a crawler is unnecessary. Each document is downloaded manually from an official government source and registered in a fixed manifest.

| Source | Use | robots.txt (checked 2026-11-29) |
|---|---|---|
| vanban.chinhphu.vn | Primary: official document text/files | `Allow: /` |
| congbao.chinhphu.vn (Official Gazette) | Primary: official published text | `Allow: /` |
| vbpl.vn (national legal database) | Primary: text + validity status | Unreachable from outside VN; check from a local machine |
| thuvienphapluat.vn | **Not used as a data source.** Manual cross-check only | `Allow: /`, but returns 403 to bots; terms of use unverified; value-added content (validity annotations, consolidations) is the site's own work |

Manifest `data/sources.yaml`, one entry per document:
```yaml
- id: "168/2024/NĐ-CP"
  source_url: "https://..."
  file: "data/raw/168-2024-ND-CP.docx"
  sha256: "..."
  downloaded_at: "2026-12-01"
  verified_validity_from: "vbpl.vn"   # where effective dates were verified
```
`ingest/fetch.py` only reads the manifest, checks file hashes and (optionally) re-downloads listed URLs. It never discovers new URLs.

**Evaluation-only sources** (not shipped in the product): open HuggingFace Vietnamese legal datasets, Zalo AI 2021 Legal Text Retrieval. Check each dataset's license before use.

**v2 (corpus expansion):** a polite crawler may be added for official government sources only: re-check robots.txt and terms of use, rate limit ≤ 1 req/s, identify with a generic User-Agent, cache raw files.

README states: *"Data consists of public legal normative documents obtained from official Vietnamese government sources."*

---

## 4. Temporal Model (core of the project)

### 4.1. Concepts
- **Provision:** a specific Article (Điều), Clause (Khoản) or Point (Điểm).
- **Provision version:** content of a provision within `[valid_from, valid_to)`. One provision may have multiple versions due to amendments.
- **Reference date `as_of`:** date used to select versions. Default: today; if the question states a violation date, use that.

### 4.2. Version selection rule
```
valid version ⇔ valid_from ≤ as_of < (valid_to ?? +∞)
```

### 4.3. Amendment consolidation
Example: Decree 123/2021 amends several clauses of Decree 100/2019.
1. Parse the amending document and detect edit commands: "sửa đổi điểm a khoản 2 Điều 5 như sau:" (amend), "bổ sung khoản 4a vào sau khoản 4" (insert), "bãi bỏ điểm c khoản 3" (repeal).
2. For each command: close the old version (`valid_to = amendment effective date`), create a new version.
3. Result: the **consolidated text** at any date, plus a change history per provision.

v1: handle common amendment patterns with regex; failed parses go to a manual review queue (`data/manual_review/*.yaml`).

### 4.4. Temporal applicability principle
General principle (exact legal basis in the Law on Handling Administrative Violations and the Law on Promulgation of Legal Documents must be verified and cited): a violation is governed by the rules in force **at the time it was committed**. Exception: newer rules that are **more favorable** to the violator (no liability or lighter liability) may apply.

System behavior:
- Answer using the document in force at the violation date.
- If the current document has a **lighter** penalty, add a note: *"Current rules impose a lighter penalty; under the more-favorable-law principle, consult the competent authority."*

---

## 5. Document Structure & Chunking

### 5.1. Penalty decree structure
Typical Article in a penalty decree:
```
Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy ... vi phạm quy tắc giao thông đường bộ
  1. Phạt tiền từ X đồng đến Y đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
     a) Behavior A;
     b) Behavior B;
  ...
  N. Ngoài việc bị phạt tiền, ... còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
     a) Thực hiện hành vi quy định tại điểm b khoản 1 ... bị tước quyền sử dụng giấy phép lái xe từ ... tháng đến ... tháng;
  M. ... còn bị trừ điểm giấy phép lái xe như sau:   (since Decree 168/2024)
     a) Thực hiện hành vi quy định tại ... bị trừ ... điểm giấy phép lái xe;
```

→ **Fine amount lives in the parent clause, behavior in the child point, while additional penalties and point deductions live in other clauses that reference back.**

### 5.2. Strategy
1. **Chunk unit = Point** (one violation behavior), context-enriched:
   ```
   [Decree 168/2024/NĐ-CP > Article 7 (motorbike riders...) > Clause 7 > Point c]
   Fine: VND ... to ...
   Behavior: Failing to obey traffic light signals.
   Additional penalty: ...   (resolved from references)
   License points deducted: ...  (resolved from references)
   Valid: 2025-01-01 → present
   ```
2. For laws (non-penalty documents): chunk unit = **Article**; Articles longer than ~800 tokens are split by Clause with a context header.
3. **Internal reference resolution:** parse phrases like "hành vi quy định tại điểm b khoản 1 Điều này", "khoản 2 Điều 5 Nghị định này" into edges in the `references_` table.

### 5.3. Structured violations
Extract a record from each Point-level chunk of a penalty decree:

| Field | Example |
|---|---|
| `vehicle_type` | `motorbike` \| `car` \| `bicycle` \| `pedestrian` \| `tractor` \| ... |
| `behavior_text` | Verbatim behavior text |
| `behavior_tags` | `["red_light", "signal"]` |
| `fine_min`, `fine_max` | Integer (VND) |
| `license_suspension` | `{min_months, max_months}` or null |
| `points_deducted` | Integer or null |
| `other_penalties` | Vehicle confiscation, ... |
| `provision_version_id` | FK |

Method: rule-based for amounts and references (highly regular structure), LLM for `behavior_tags`, with **cross-checking** (any amount returned by the LLM must appear verbatim in the source text).

Benefit: "how much is the fine" questions are answered via **structured lookup** (exact numbers), while text RAG provides explanation and citations.

### 5.4. Parser validation & coverage (v1, required)
Regex parsing is the default (legal text is highly formulaic; corpus is ~10 documents), but silent errors are unacceptable. Strategy: **regex → validation → manual review**; LLM fallback only for leftovers in v2.

Regex is expected to struggle with: list/nested references ("các điểm a, b và đ khoản 2; khoản 3 Điều 5"), cross-document references, exclusions ("trừ ..."), multi-command amendments, and formatting noise. Mitigations: Unicode NFC normalization and line re-joining before parsing; a small hand-written reference parser (tokenizer + grammar) instead of one large regex; a name → `document_id` alias table for cross-document references.

Invariant checks (`ingest/validate.py`, run after every ingest step):

| Group | Checks |
|---|---|
| Structure | Article numbers contiguous and match the table of contents; Clauses 1..N contiguous; Points follow Vietnamese order (a, b, c, d, đ, e, ...) |
| Numeric | `fine_min < fine_max`; amounts within plausible range; fine brackets non-decreasing across clauses within an Article (warning, not error) |
| References | Every reference resolves to an existing provision; no reference cycles |
| Temporal | `valid_from < valid_to`; for any date, each provision has **at most one** valid version; no gaps inside a document's validity |
| Consolidation | Every amendment command targets an existing provision in the amended document |
| Extraction | Every number produced by the LLM appears verbatim in the source text |

Failures are written to `data/manual_review/` with the failing check and reason; nothing is silently dropped.

Coverage report (`data/reports/ingest_<date>.json`), per document:
- provisions parsed / structural checks passed (%)
- references resolved automatically (%)
- amendments applied automatically (%)
- violations extracted with all required fields (%)

Precision: a manual spot-check of 50 random records per run against the source text; result recorded in the report.
CI fails if coverage drops below the last accepted baseline.

### 5.5. Rule–sanction linking (stretch goal, after M5)
Laws state **rules** ("motorbike riders must wear helmets"); penalty decrees state **sanctions** ("not wearing a helmet: fine X–Y"). Complete answers cite both. Decrees usually do not cite the law article per behavior, so links are **inferred**:

```
for each violation:
  1. candidate law Articles = top-5 by embedding similarity,
     restricted to laws valid in the same period
     (Decree 100/2019 ↔ Road Traffic Law 2008; Decree 168/2024 ↔ Traffic Order & Safety Law 2024)
  2. LLM judge: "Does this behavior violate the rule in this Article?" → yes/no + confidence
  3. high confidence → store; medium → manual review; low → discard
  4. store in references_ with ref_type = 'sanctions_rule', confidence, verified flag
```

Scope for the first iteration: the **~50 most common behaviors** (red light, alcohol, helmet, speed, lane, phone use, ...), 100% manually verified. Expand only after measuring link precision.

Query time: reference expansion (§7.2 step 3) follows `sanctions_rule` in both directions: violation → rule, rule → violation. Answers are structured as **Rule** [law citation] + **Penalty** [decree citation].

Risk: wrong links produce plausible but incorrect answers → confidence threshold, `verified` flag (only verified links used in production), temporal consistency check (both ends valid at `as_of`).

---

## 6. Database Schema (Postgres + pgvector)

```sql
CREATE TABLE documents (
  id              TEXT PRIMARY KEY,          -- '168/2024/NĐ-CP'
  title           TEXT NOT NULL,
  doc_type        TEXT NOT NULL,             -- 'law' | 'decree' | 'circular' | ...
  issuer          TEXT,
  issued_date     DATE,
  effective_from  DATE NOT NULL,
  effective_to    DATE,                      -- NULL = in force
  status          TEXT NOT NULL,             -- 'in_force' | 'expired' | 'partially_expired'
  source_url      TEXT,
  raw_html_path   TEXT
);

CREATE TABLE provisions (
  id          TEXT PRIMARY KEY,              -- '168/2024/NĐ-CP#D7.K7.c'
  document_id TEXT REFERENCES documents(id),
  article     TEXT, clause TEXT, point TEXT,
  parent_id   TEXT REFERENCES provisions(id),
  heading     TEXT
);

CREATE TABLE provision_versions (
  id              BIGSERIAL PRIMARY KEY,
  provision_id    TEXT REFERENCES provisions(id),
  content         TEXT NOT NULL,
  context_header  TEXT NOT NULL,             -- breadcrumb + parent clause fine
  valid_from      DATE NOT NULL,
  valid_to        DATE,
  amended_by      TEXT REFERENCES documents(id),
  embedding       VECTOR(1024)
);
CREATE INDEX ON provision_versions USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON provision_versions (valid_from, valid_to);

CREATE TABLE references_ (
  from_provision  TEXT REFERENCES provisions(id),
  to_provision    TEXT REFERENCES provisions(id),
  ref_type        TEXT,                      -- 'additional_penalty' | 'point_deduction' | 'guidance' | 'amends' | 'replaces' | 'sanctions_rule' | 'other'
  source          TEXT NOT NULL DEFAULT 'regex',  -- 'regex' | 'llm' | 'manual'
  confidence      REAL,                      -- for inferred links (sanctions_rule)
  verified        BOOLEAN NOT NULL DEFAULT false
);

CREATE TABLE violations (
  id                    BIGSERIAL PRIMARY KEY,
  provision_version_id  BIGINT REFERENCES provision_versions(id),
  vehicle_type          TEXT,
  behavior_text         TEXT,
  behavior_tags         TEXT[],
  fine_min              BIGINT, fine_max BIGINT,
  suspension_min_months INT, suspension_max_months INT,
  points_deducted       INT,
  other_penalties       JSONB
);

CREATE TABLE feedback (
  id BIGSERIAL PRIMARY KEY, trace_id TEXT, rating SMALLINT, comment TEXT, created_at TIMESTAMPTZ DEFAULT now()
);
```

---

## 7. Architecture

### 7.1. Ingestion pipeline (offline, scheduled)
```
fetch (manifest) ──► parse (Article/Clause/Point) ──► consolidate (apply amendments → versions)
      ──► resolve references ──► build context headers ──► extract violations
      ──► validate (invariants + coverage report) ──► embed ──► load Postgres + build BM25 index
      ──► [stretch] link rules ↔ sanctions
```
- Every step is idempotent with versioned outputs (`data/processed/<step>/`) for debugging and partial re-runs.
- Parser unit tests use real document excerpts as fixtures.

### 7.2. Query pipeline (online)
```
Question
  │
  ├─► 1. Query understanding (small/cheap LLM, structured output)
  │      → { intent: fine_lookup | compare_over_time | rule_question | out_of_scope,
  │          as_of: date | null, vehicle_type, behavior_keywords, rewritten_query }
  │
  ├─► 2a. Structured lookup (if intent = fine_lookup / compare_over_time)
  │       violations JOIN provision_versions WHERE valid at as_of AND vehicle_type matches
  │       (vehicle_type = null → all vehicle types, grouped per type; US-01 AC2)
  │
  ├─► 2b. Hybrid retrieval (always)
  │       BM25 (pyvi tokenized) ∪ dense (pgvector), filtered by as_of → RRF fusion → top 30
  │
  ├─► 3. Reference expansion: add referenced provisions (additional penalties, point deductions;
  │      [stretch] verified rule ↔ sanction links, valid at as_of)
  │
  ├─► 4. Rerank (cross-encoder) → top 5–8
  │
  ├─► 5. Generate (LLM): mandatory [provision_id] citations, state the as_of date applied
  │
  ├─► 6. Citation verification
  │       - does each provision_id exist and appear in the context?
  │       - do numbers (VND, months, points) match the source?
  │       → on failure: regenerate once, then flag "low confidence"
  │
  └─► 7. Response: answer + citations (verbatim) + as_of + confidence + disclaimer
```

### 7.3. Refusal
- `intent = out_of_scope` → refuse.
- Top rerank score < threshold (tuned on eval set) → "No matching provision found".
- `as_of` earlier than the earliest document in the corpus → out of data range notice.

---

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
| Reranker | `BAAI/bge-reranker-v2-m3`, served as **ONNX int8** | Multilingual cross-encoder; rerank top ~20 only to bound CPU latency |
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
| UI | Tailwind CSS + shadcn/ui (Sheet for citation panel, Calendar for date picker) |
| Answer rendering | `react-markdown` with a custom renderer turning `[n]` into clickable citations |
| Timeline | Recharts or plain CSS timeline |
| API types | Generated from FastAPI OpenAPI via `openapi-typescript` |
| Tests | Vitest + Testing Library; Playwright for one main E2E flow |
| Hosting | Azure Static Web Apps (Free) |

Backend enables CORS for the Static Web Apps domain only.

### 8.3. Azure deployment

```
User
 ├─► Azure Static Web Apps (Free)                 ← React SPA
 └─► Azure Container Apps (Consumption)           ← FastAPI + ONNX models (~2 vCPU / 4 GiB)
        │   minReplicas = 0 (scale to zero)
        ├─► Azure Database for PostgreSQL Flexible Server (B1ms) + pgvector
        ├─► Azure OpenAI (Microsoft Foundry)
        └─► Langfuse Cloud

GitHub Actions ─► build image ─► GHCR ─► deploy Container Apps (OIDC federated credentials, no stored secrets)
Ingestion (offline): local machine / Kaggle GPU ─► writes directly to Postgres
Secrets: Container Apps secrets (Key Vault optional)
IaC: Bicep (infra/)
```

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

### 8.5. CI/CD
- PR: lint (ruff, eslint), unit tests (pytest, Vitest), parser coverage gate (§5.4), small smoke eval (~20 questions via DeepEval pytest, no-regression threshold).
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

---

## 9. API

```
POST /api/ask
  body: { "question": str, "as_of": "YYYY-MM-DD" | null, "stream": bool }
  resp: { "answer": str, "as_of_used": date, "intent": str,
          "citations": [{ "provision_id", "document_title", "path", "content", "valid_from", "valid_to" }],
          "structured": [ violation... ] | null,
          "confidence": "high" | "low", "trace_id": str }

GET  /api/provisions/{provision_id}/history     → versions over time
GET  /api/violations?vehicle_type=&tag=&as_of=   → structured lookup
POST /api/feedback  { trace_id, rating, comment }
GET  /api/health
```

---

## 10. UI
- Question box + **"Violation date" picker** (default: today; auto-filled if a date is detected in the question).
- Streaming answer; clickable citations `[1]` → side panel with verbatim text + document path.
- **Penalty card** (from structured lookup): fine, license suspension, points deducted.
- **Timeline view** for `compare_over_time`: same behavior's fine across Decree 46 → 100 (+123) → 168.
- Persistent banner: *"For reference only, not legal advice. Data updated as of ..."* (shown in Vietnamese in the UI).
- 👍/👎 + comment.
- Cold-start state: "Waking up the server, this may take up to a minute…" when the API is slow to respond.
- UI language: Vietnamese.

---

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
| Answer | **Fine Accuracy** (exact match on VND/months/points), Citation Precision/Recall, Faithfulness (LLM-as-judge), project-specific G-Eval criteria (§11.5) |
| Refusal | Refusal precision/recall on group E |
| System | Latency p50/p95, cost per query |
| Data | Parser coverage (%), spot-check precision (%), rule–sanction link precision (stretch) |

### 11.3. Baselines & ablation (results table in README)
| # | Configuration |
|---|---|
| B0 | LLM without RAG (closed-book) |
| B1 | Naive RAG: 512-token chunks, dense only, no temporal filter |
| E1 | + Point-level chunks with context header |
| E2 | + hybrid BM25 + dense (RRF) |
| E3 | + temporal filter (`as_of`) |
| E4 | + reference expansion |
| E4b | + rule–sanction links (stretch; measured on group D dual-citation questions) |
| E5 | + reranker |
| E6 | + structured lookup |
| E7 | + citation verification (full system) |

**Core hypothesis:** B1 fails substantially on groups B and C by mixing documents from different periods; E3 strongly improves those groups. This is the project's headline result. If results do not confirm it, report honestly and analyze why.

Results are always reported **per group (A–E)**, never only as an overall average, since aggregate scores hide the temporal failure mode.

### 11.4. Methodology & pitfalls

| Pitfall | Rule |
|---|---|
| Overfitting to the eval set | Stratified split by group: **dev ~200 / test ~100**. Tune prompts, thresholds and configs on dev only. Test is run **only for final reported results** (and at most once per milestone). |
| Small samples (e.g. group C = 40) | Report **95% bootstrap confidence intervals** (1,000 resamples) per metric and group; treat differences inside overlapping CIs as inconclusive. |
| LLM-as-judge bias | Prefer deterministic metrics (Fine Accuracy, Citation P/R). Faithfulness judge is calibrated against ~30 human-graded samples; report judge–human agreement. Judge model differs from the generation model where possible. |
| Lexical leakage from LLM-drafted questions | **20–30% of questions written manually in colloquial language** (e.g. "bị thổi phạt đèn đỏ", "uống bia lái xe"), tagged `style: colloquial`; metrics also reported for this subset. |
| Non-reproducible runs | Each run saves config, git commit hash, model IDs/deployments, prompt versions, `as_of` defaults and dataset version to `eval/reports/<run_id>/`. |
| Answer number parsing | Fine Accuracy extracts numbers from answers with a deterministic parser (handles "800.000 đồng", "800 nghìn", "0,8 triệu"); parser has its own unit tests. |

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

---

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
│   ├── llm/                 # provider abstraction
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
└── tests/
    ├── fixtures/            # real document excerpts for parser tests
    └── ...
```

---

## 13. Milestones

| # | Timeline | Scope | Done when |
|---|---|---|---|
| M1 | Week 1 | Manually download ~10 documents from official sources into `sources.yaml`; verify document list & effective dates; Article/Clause/Point parser | 100% of Decree 168/2024 Articles parsed correctly (fixture tests) |
| M2 | Week 2 | Consolidate Decree 100 + 123; versions table; references; validation + coverage report | Consolidated text of one Article retrievable at 3 different dates; coverage report generated; spot-check precision recorded |
| M3 | Week 3 | Eval set v1 (≥150 questions, dev/test split, ≥20% colloquial) + baselines B0, B1 | Baseline numbers with CIs available, before any improvement |
| M4 | Week 4 | Hybrid + temporal filter + reference expansion + rerank (E1–E5) | Ablation table E1–E5 |
| M5 | Week 5 | Structured extraction + citation verification (E6–E7); API | Fine Accuracy measured; `/api/ask` works end-to-end |
| M6 | Week 6 | React SPA, ONNX int8 models, Docker, Langfuse; Bicep + GitHub Actions deploy to Azure | Public Static Web Apps URL live; budget alerts active; cold start measured |
| M7 | Week 7 | Full eval set (300), HuggingFace release, README + demo GIF, technical blog post | Dataset public; README has results table |
| M8 | Stretch | Rule–sanction linking for ~50 common behaviors (§5.5) | Links 100% manually verified; E4b row in ablation table |

---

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

---

## 15. Open Questions
1. Include guidance Circulars (e.g. penalty procedures, driver training/testing) in v1 or defer to v2?
2. Support multi-turn follow-ups ("what about cars?") in v1?
3. Which Azure OpenAI models (small vs strong) are available in the chosen region? Compare against one open-weight model from Foundry?
4. License for the published benchmark (proposed CC BY 4.0) and redistribution of verbatim legal text.

---

## 16. Target CV Bullets (fill in numbers when done)
- Built a temporal-aware RAG system for Vietnamese traffic law that answers **as of the violation date**, consolidating *N* legal documents and amendments into versioned provisions.
- Improved fine-amount accuracy on time-sensitive questions from *X%* (naive RAG) to *Y%* via temporal filtering, structure-aware chunking, hybrid retrieval and reranking.
- Designed citation and numeric verification, reducing hallucinated citations to *Z%*; released **LuatGT-TemporalQA** (300 questions) on HuggingFace.
- Shipped on Azure (Container Apps, PostgreSQL/pgvector, Static Web Apps, Azure OpenAI) with Bicep IaC and GitHub Actions CI/CD; FastAPI backend with ONNX int8 models, React frontend; traced with Langfuse (p95 latency *T*s, cost *C*/query, ~$*M*/month).
