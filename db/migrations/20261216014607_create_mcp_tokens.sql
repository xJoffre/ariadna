-- migrate:up
CREATE TABLE mcp_tokens (
    token_hash bytea PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL
);
COMMENT ON TABLE mcp_tokens IS 'Bearer tokens that let an MCP client search and read documents as one user in one organization.';
COMMENT ON COLUMN mcp_tokens.token_hash IS 'SHA-256 of the token; the token itself is shown once and never stored.';
COMMENT ON COLUMN mcp_tokens.organization_id IS 'Organization the token searches in.';
COMMENT ON COLUMN mcp_tokens.user_id IS 'User whose permissions the token carries; it stops working if the user leaves the organization.';
COMMENT ON COLUMN mcp_tokens.created_at IS 'When the token was issued.';
COMMENT ON COLUMN mcp_tokens.expires_at IS 'When the token stops working.';
ALTER TABLE mcp_tokens ENABLE ROW LEVEL SECURITY;
CREATE POLICY mcp_tokens_organization ON mcp_tokens TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY mcp_tokens_organization ON mcp_tokens IS 'Requests only see and write rows of the organization taken from their session.';
GRANT INSERT ON mcp_tokens TO ariadna_app;

-- migrate:down
DROP TABLE mcp_tokens;
