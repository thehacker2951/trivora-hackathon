-- Project Echo schema (Gemini embeddings: 768 dimensions)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id            SERIAL PRIMARY KEY,
  title         TEXT NOT NULL,
  source_type   TEXT,
  project       TEXT,
  author        TEXT,
  doc_date      DATE,
  s3_key        TEXT,
  content_hash  TEXT UNIQUE,
  status        TEXT DEFAULT 'processing',
  created_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS knowledge_units (
  id             SERIAL PRIMARY KEY,
  doc_id         INT REFERENCES documents(id),
  chunk_index    INT,
  content        TEXT NOT NULL,
  unit_type      TEXT DEFAULT 'chunk',   -- chunk | decision | claim | event | lesson | issue_fix
  summary        TEXT,
  rationale      TEXT,
  project        TEXT,
  owner          TEXT,
  unit_date      DATE,
  metadata       JSONB DEFAULT '{}',
  status         TEXT DEFAULT 'active',  -- active | superseded | conflicted
  supersedes_id  INT REFERENCES knowledge_units(id),
  embedding      vector(768),
  tsv            tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
  created_at     TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ku_embedding_idx ON knowledge_units USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS ku_tsv_idx       ON knowledge_units USING gin (tsv);
CREATE INDEX IF NOT EXISTS ku_project_idx   ON knowledge_units (project, status);

CREATE TABLE IF NOT EXISTS conflicts (
  id SERIAL PRIMARY KEY,
  unit_a INT REFERENCES knowledge_units(id),
  unit_b INT REFERENCES knowledge_units(id),
  description TEXT,
  resolved BOOLEAN DEFAULT false
);

CREATE TABLE IF NOT EXISTS discoveries (
  id SERIAL PRIMARY KEY,
  trigger_text TEXT,
  matched_unit INT REFERENCES knowledge_units(id),
  why_relevant TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chat_messages (
  id SERIAL PRIMARY KEY,
  session_id TEXT, role TEXT, content TEXT,
  cited_ids INT[], created_at TIMESTAMPTZ DEFAULT now()
);