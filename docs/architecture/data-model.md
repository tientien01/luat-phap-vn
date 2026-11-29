# Data Model

> Part of [SPEC](../../SPEC.md). Section numbers (§) are global across the spec.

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
