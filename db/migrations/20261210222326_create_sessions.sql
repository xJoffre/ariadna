-- migrate:up
CREATE TABLE sessions (
    token_hash bytea PRIMARY KEY CHECK (octet_length(token_hash) = 32),
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    organization_id uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    FOREIGN KEY (organization_id, user_id) REFERENCES memberships (organization_id, user_id) ON DELETE SET NULL (organization_id)
);
CREATE INDEX sessions_user_id ON sessions (user_id);
COMMENT ON TABLE sessions IS 'Signed-in browser sessions. Global like users: the active organization is chosen per session.';
COMMENT ON COLUMN sessions.token_hash IS 'SHA-256 of the session cookie token; the token itself is never stored.';
COMMENT ON COLUMN sessions.user_id IS 'User the session belongs to.';
COMMENT ON COLUMN sessions.organization_id IS 'Organization the user is working in; must be one of their memberships, null until chosen.';
COMMENT ON COLUMN sessions.created_at IS 'When the user signed in.';
COMMENT ON COLUMN sessions.expires_at IS 'After this moment the session is no longer valid.';

-- migrate:down
DROP TABLE sessions;
