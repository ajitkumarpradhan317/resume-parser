CREATE TABLE IF NOT EXISTS candidates (
    id          SERIAL PRIMARY KEY,
    filename    TEXT NOT NULL,
    name        TEXT,
    email       TEXT,
    phone       TEXT,
    skills      TEXT[] NOT NULL DEFAULT '{}',
    education   TEXT[] NOT NULL DEFAULT '{}',
    raw_text    TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_candidates_skills ON candidates USING GIN (skills);
CREATE INDEX IF NOT EXISTS idx_candidates_fts
    ON candidates USING GIN (to_tsvector('english', raw_text));
