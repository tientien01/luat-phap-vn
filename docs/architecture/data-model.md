# Data Model

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

## 6. Database Schema (Postgres + pgvector)

Source of truth: `src/luatgt/db/schema.py`; loader `python -m luatgt.db.load`
(M6a step 3 decisions: `chunks` table, exact pgvector search).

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
  amended_by      TEXT                       -- amending provision id ('doc#D2.K1')
);
CREATE INDEX ON provision_versions (valid_from, valid_to);

-- Retrieval unit (§5): a Point (decrees) or an Article/Clause (laws) over
-- one validity interval, with its context header; it may hold several
-- provisions, so it is not a provision version. `ord` is the order the
-- in-memory BM25 index and the dense ranking share (ties by ord).
-- Exact inner-product search: no ANN index (HNSW + the as_of filter drops hits).
CREATE TABLE chunks (
  id             TEXT PRIMARY KEY,           -- '<unit id>@<valid_from>'
  ord            INT UNIQUE NOT NULL,
  text           TEXT NOT NULL,
  document_id    TEXT REFERENCES documents(id),
  provision_ids  TEXT[] NOT NULL,
  valid_from     DATE NOT NULL,
  valid_to       DATE,
  embedding      VECTOR(1024) NOT NULL,
  embedder       TEXT NOT NULL               -- model name; must match the API's (§8.1)
);

CREATE TABLE references_ (
  id              BIGSERIAL PRIMARY KEY,
  from_provision  TEXT REFERENCES provisions(id),
  to_provision    TEXT REFERENCES provisions(id),
  ref_type        TEXT,                      -- 'additional_penalty' | 'point_deduction' | 'guidance' | 'amends' | 'replaces' | 'sanctions_rule' | 'other'
  source          TEXT NOT NULL DEFAULT 'regex',  -- 'regex' | 'llm' | 'manual'
  confidence      REAL,                      -- for inferred links (sanctions_rule)
  verified        BOOLEAN NOT NULL DEFAULT false,
  valid_from      DATE NOT NULL,             -- the referencing version's validity
  valid_to        DATE
);

CREATE TABLE violations (
  id                    BIGSERIAL PRIMARY KEY,
  provision_version_id  BIGINT REFERENCES provision_versions(id),
  provision_id          TEXT NOT NULL REFERENCES provisions(id),
  document_id           TEXT NOT NULL REFERENCES documents(id),
  vehicle_type          TEXT,
  behavior_text         TEXT,
  behavior_tags         TEXT[],
  fine_min              BIGINT, fine_max BIGINT,
  org_fine_min          BIGINT, org_fine_max BIGINT,
  suspension_min_months INT, suspension_max_months INT,
  points_deducted       INT,
  other_penalties       JSONB,
  source_ids            TEXT[] NOT NULL,     -- provisions backing the record
  valid_from            DATE NOT NULL,
  valid_to              DATE
);

CREATE TABLE feedback (
  id BIGSERIAL PRIMARY KEY, trace_id TEXT, rating SMALLINT, comment TEXT, created_at TIMESTAMPTZ DEFAULT now()
);
```
