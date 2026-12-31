CREATE TABLE IF NOT EXISTS basira.store_snapshots (
    store_id text NOT NULL REFERENCES basira.stores(store_id) ON DELETE CASCADE,
    snapshot_id text NOT NULL,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (store_id, snapshot_id)
);
