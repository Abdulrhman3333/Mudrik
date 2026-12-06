-- 3.1 Postgres schema for sessions, messages and append-only spec versions (build spec section 12).
-- Runtime currently uses backend.repository.InMemoryRepository; a Postgres Repository using this
-- schema is TODO for deployment (6.3). Company ownership columns arrive with 002_company.sql / 6.2.

CREATE TABLE sessions (
  id UUID PRIMARY KEY,
  state TEXT NOT NULL CHECK (state IN ('intake','clarifying','generating','editing','impact_confirm',
    'diagnosing','ready','submitted','in_review','approved','changes_requested','declined','withdrawn')),
  mode TEXT NOT NULL DEFAULT 'live' CHECK (mode IN ('fixture','live')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE messages (
  id BIGSERIAL PRIMARY KEY,
  session_id UUID NOT NULL REFERENCES sessions(id),
  role TEXT NOT NULL CHECK (role IN ('client','assistant','system')),
  text TEXT NOT NULL,
  selected_component_id TEXT,
  route TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE spec_versions (
  session_id UUID NOT NULL REFERENCES sessions(id),
  version INTEGER NOT NULL CHECK (version > 0),
  spec JSONB NOT NULL,
  parent_version INTEGER,
  restored_from INTEGER,
  change_summary TEXT NOT NULL DEFAULT '',
  change_type TEXT NOT NULL,
  created_by TEXT NOT NULL DEFAULT 'client',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (session_id, version),
  FOREIGN KEY (session_id, parent_version) REFERENCES spec_versions(session_id, version)
);

-- Versions are append-only: restore inserts a copy, nothing is updated or deleted.
CREATE FUNCTION forbid_spec_version_change() RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'spec_versions is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER spec_versions_append_only
  BEFORE UPDATE OR DELETE ON spec_versions
  FOR EACH ROW EXECUTE FUNCTION forbid_spec_version_change();
