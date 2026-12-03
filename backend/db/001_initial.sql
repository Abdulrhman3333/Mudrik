-- TODO(M1 3.1): review this draft migration; use transactional append-only versions.
CREATE TABLE sessions (id UUID PRIMARY KEY, state TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE messages (id BIGSERIAL PRIMARY KEY, session_id UUID NOT NULL REFERENCES sessions(id), body JSONB NOT NULL, created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE spec_versions (session_id UUID NOT NULL REFERENCES sessions(id), version INTEGER NOT NULL CHECK(version>0), spec JSONB NOT NULL, created_at TIMESTAMPTZ DEFAULT now(), PRIMARY KEY(session_id,version));
-- TODO: prevent update/delete of version history; add company ownership before deployment.
