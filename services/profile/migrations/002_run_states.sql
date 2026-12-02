CREATE TABLE IF NOT EXISTS run_states (
    run_id VARCHAR(128) PRIMARY KEY,
    revision INTEGER NOT NULL CONSTRAINT run_states_revision_nonnegative CHECK (revision >= 0),
    updated_at TIMESTAMPTZ NOT NULL,
    payload JSONB NOT NULL,
    trace_steps INTEGER NOT NULL,
    trace_cost_usd DOUBLE PRECISION NOT NULL,
    trace_cache_hits INTEGER NOT NULL,
    trace_errors INTEGER NOT NULL
);
