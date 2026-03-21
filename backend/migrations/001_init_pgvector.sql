-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- documents: general document store
CREATE TABLE IF NOT EXISTS documents (
    id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    content  text NOT NULL,
    embedding vector(384),
    metadata jsonb DEFAULT '{}'
);

-- skills_taxonomy: O*NET skill index
CREATE TABLE IF NOT EXISTS skills_taxonomy (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id    text UNIQUE NOT NULL,
    name        text NOT NULL,
    category    text,
    onet_code   text,
    description text,
    embedding   vector(384)
);

-- resume_chunks: per-session resume embeddings
CREATE TABLE IF NOT EXISTS resume_chunks (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id text NOT NULL,
    content    text NOT NULL,
    embedding  vector(384),
    metadata   jsonb DEFAULT '{}'
);

-- HNSW indexes for approximate nearest-neighbor search
CREATE INDEX IF NOT EXISTS documents_embedding_idx
    ON documents USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS skills_taxonomy_embedding_idx
    ON skills_taxonomy USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS resume_chunks_embedding_idx
    ON resume_chunks USING hnsw (embedding vector_cosine_ops);
