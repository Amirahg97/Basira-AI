CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS basira.stores (
    store_id text PRIMARY KEY CHECK (length(store_id) BETWEEN 1 AND 80),
    name text NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    synthetic boolean NOT NULL DEFAULT true CHECK (synthetic),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS basira.knowledge_passages (
    store_id text NOT NULL REFERENCES basira.stores(store_id) ON DELETE CASCADE,
    passage_id text NOT NULL,
    model_id text NOT NULL,
    title text NOT NULL,
    body text NOT NULL,
    source_uri text NOT NULL,
    content_sha256 char(64) NOT NULL,
    embedding vector(8) NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (store_id, passage_id, model_id)
);

CREATE TABLE IF NOT EXISTS basira.reports (
    store_id text NOT NULL REFERENCES basira.stores(store_id) ON DELETE CASCADE,
    report_id text NOT NULL,
    title text NOT NULL,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (store_id, report_id)
);

CREATE TABLE IF NOT EXISTS basira.conversation_turns (
    store_id text NOT NULL REFERENCES basira.stores(store_id) ON DELETE CASCADE,
    conversation_id text NOT NULL,
    turn_id text NOT NULL,
    question text NOT NULL,
    answer text NOT NULL,
    citations jsonb NOT NULL CHECK (jsonb_typeof(citations) = 'array'),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (store_id, conversation_id, turn_id)
);
