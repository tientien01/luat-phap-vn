"""SPEC §6 schema, plus the retrieval `chunks` table (user decision,
plan M6a step 3): chunks, not provision versions, carry the embeddings."""

import psycopg

# asks per UTC day across all clients: survives scale-to-zero (plan A4);
# `PgStore.take_ask` creates it on first use, since only `luatgt.db.load`
# applies SCHEMA and the served database predates the table
ASK_DAYS = """
CREATE TABLE IF NOT EXISTS ask_days (day DATE PRIMARY KEY, asks INTEGER NOT NULL);
"""

SCHEMA = (
    ASK_DAYS
    + """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id              TEXT PRIMARY KEY,
  title           TEXT NOT NULL,
  doc_type        TEXT NOT NULL,
  issuer          TEXT,
  issued_date     DATE,
  effective_from  DATE NOT NULL,
  effective_to    DATE,
  status          TEXT NOT NULL,
  source_url      TEXT,
  raw_html_path   TEXT
);

CREATE TABLE IF NOT EXISTS provisions (
  id          TEXT PRIMARY KEY,
  document_id TEXT REFERENCES documents(id),
  article     TEXT, clause TEXT, point TEXT,
  parent_id   TEXT REFERENCES provisions(id),
  heading     TEXT
);

CREATE TABLE IF NOT EXISTS provision_versions (
  id              BIGSERIAL PRIMARY KEY,
  provision_id    TEXT REFERENCES provisions(id),
  content         TEXT NOT NULL,
  context_header  TEXT NOT NULL,
  valid_from      DATE NOT NULL,
  valid_to        DATE,
  amended_by      TEXT  -- the amending provision id ("doc#D2.K1"), not a document
);
CREATE INDEX IF NOT EXISTS provision_versions_valid
  ON provision_versions (valid_from, valid_to);

CREATE TABLE IF NOT EXISTS references_ (
  id              BIGSERIAL PRIMARY KEY,
  from_provision  TEXT REFERENCES provisions(id),
  to_provision    TEXT REFERENCES provisions(id),
  ref_type        TEXT,
  source          TEXT NOT NULL DEFAULT 'regex',
  confidence      REAL,
  verified        BOOLEAN NOT NULL DEFAULT false,
  valid_from      DATE NOT NULL,  -- the referencing version's validity
  valid_to        DATE
);

CREATE TABLE IF NOT EXISTS violations (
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
  source_ids            TEXT[] NOT NULL,
  valid_from            DATE NOT NULL,
  valid_to              DATE
);

-- exact search over ~5k rows: no ANN index (HNSW + a WHERE filter drops hits)
CREATE TABLE IF NOT EXISTS chunks (
  id             TEXT PRIMARY KEY,
  ord            INT UNIQUE NOT NULL,
  text           TEXT NOT NULL,
  document_id    TEXT REFERENCES documents(id),
  provision_ids  TEXT[] NOT NULL,
  valid_from     DATE NOT NULL,
  valid_to       DATE,
  embedding      VECTOR(1024) NOT NULL,
  embedder       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
  id BIGSERIAL PRIMARY KEY, trace_id TEXT, rating SMALLINT, comment TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

"""
)

# every table but `feedback` and `ask_days`, children first
CONTENT = (
    "chunks",
    "violations",
    "references_",
    "provision_versions",
    "provisions",
    "documents",
)


# The role `/mcp` reads with (SPEC §17.5), run once by an admin; the password
# is set outside the repository (`ALTER ROLE luatgt_reader PASSWORD ...`).
# SELECT on the corpus tables only: never `feedback` (user comments) or
# `ask_days`. The role can turn its read-only default off, so the guard is
# the missing write grants.
READER_ROLE_SQL = (
    "CREATE ROLE luatgt_reader LOGIN;\n"
    "GRANT USAGE ON SCHEMA public TO luatgt_reader;\n"
    + "".join(f"GRANT SELECT ON {t} TO luatgt_reader;\n" for t in CONTENT)
    + "ALTER ROLE luatgt_reader SET default_transaction_read_only = on;\n"
)


def apply(conn: psycopg.Connection) -> None:
    """Create what is missing; never drops anything."""
    conn.execute(SCHEMA)
