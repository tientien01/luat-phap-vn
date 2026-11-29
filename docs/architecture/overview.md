# Architecture Overview

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 7. Architecture

### 7.1. Ingestion pipeline (offline, scheduled)
```mermaid
flowchart TD
  fetch["fetch (manifest)"] --> parse["parse (Article/Clause/Point)"]
  parse --> consolidate["consolidate (apply amendments → versions)"]
  consolidate --> refs["resolve references"]
  refs --> headers["build context headers"]
  headers --> extract["extract violations"]
  extract --> validate["validate (invariants + coverage report)"]
  validate --> embed["embed"]
  embed --> load["load Postgres + build BM25 index"]
  load -.-> link["[stretch] link rules ↔ sanctions"]
```
- Every step is idempotent with versioned outputs (`data/processed/<step>/`) for debugging and partial re-runs.
- Parser unit tests use real document excerpts as fixtures.

### 7.2. Query pipeline (online)
```mermaid
flowchart TD
  q(["Question"]) --> qu["1. Query understanding<br/>(small/cheap LLM, structured output)<br/>→ { intent: fine_lookup | compare_over_time | rule_question | out_of_scope,<br/>as_of: date | null, vehicle_type, behavior_keywords, rewritten_query }"]
  qu -->|"intent = fine_lookup / compare_over_time"| sl["2a. Structured lookup<br/>violations JOIN provision_versions<br/>WHERE valid at as_of AND vehicle_type matches<br/>(vehicle_type = null → all vehicle types,<br/>grouped per type; US-01 AC2)"]
  qu -->|always| hr["2b. Hybrid retrieval<br/>BM25 (pyvi tokenized) ∪ dense (pgvector),<br/>filtered by as_of → RRF fusion → top 30"]
  hr --> exp["3. Reference expansion<br/>add referenced provisions (additional penalties, point deductions;<br/>[stretch] verified rule ↔ sanction links, valid at as_of)"]
  exp --> rr["4. Rerank (cross-encoder) → top 5–8"]
  rr --> gen["5. Generate (LLM)<br/>mandatory [provision_id] citations,<br/>state the as_of date applied"]
  sl --> gen
  gen --> ver["6. Citation verification<br/>- does each provision_id exist and appear in the context?<br/>- do numbers (VND, months, points) match the source?"]
  ver -->|"fail: regenerate once"| gen
  ver -->|"fails again"| low["flag &quot;low confidence&quot;"]
  ver -->|pass| resp(["7. Response<br/>answer + citations (verbatim) + as_of<br/>+ confidence + disclaimer"])
  low --> resp
```

### 7.3. Refusal
- `intent = out_of_scope` → refuse.
- Top rerank score < threshold (tuned on eval set) → "No matching provision found".
- `as_of` earlier than the earliest document in the corpus → out of data range notice.
