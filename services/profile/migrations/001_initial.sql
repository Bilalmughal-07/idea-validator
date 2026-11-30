-- PostgreSQL reference migration for M2. The service also calls SQLAlchemy metadata.create_all
-- for local development; production deployment must run versioned migrations before serving.
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(128) PRIMARY KEY,
    email VARCHAR(320) NOT NULL UNIQUE,
    password_hash VARCHAR(512) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
    user_id VARCHAR(128) PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    skills JSONB NOT NULL,
    hours_per_week INTEGER NOT NULL,
    weeks_available INTEGER NOT NULL,
    team_size INTEGER NOT NULL,
    compute VARCHAR(32) NOT NULL,
    goal VARCHAR(32) NOT NULL,
    interests JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS ideas (
    id VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL REFERENCES users(id),
    title VARCHAR(300) NOT NULL,
    source VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS idea_versions (
    idea_id VARCHAR(128) NOT NULL REFERENCES ideas(id),
    version INTEGER NOT NULL,
    verdict_id VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (idea_id, version)
);

CREATE TABLE IF NOT EXISTS verdicts (
    id VARCHAR(128) PRIMARY KEY,
    idea_id VARCHAR(128) NOT NULL,
    version INTEGER NOT NULL,
    verdict VARCHAR(32) NOT NULL,
    score DOUBLE PRECISION NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS dimension_scores (
    id VARCHAR(128) PRIMARY KEY,
    verdict_id VARCHAR(128) NOT NULL REFERENCES verdicts(id),
    dimension VARCHAR(64) NOT NULL,
    score DOUBLE PRECISION NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    evidence JSONB NOT NULL,
    reason TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approvals (
    run_id VARCHAR(128) PRIMARY KEY,
    action VARCHAR(64) NOT NULL,
    decision VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    run_id VARCHAR(128) PRIMARY KEY,
    idea_id VARCHAR(128),
    turns JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS traces_index (
    run_id VARCHAR(128) PRIMARY KEY,
    cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS cache_versions (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(128) NOT NULL,
    cache_name VARCHAR(64) NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL,
    UNIQUE (user_id, cache_name)
);
