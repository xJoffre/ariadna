-- migrate:up
CREATE TABLE user_credentials (
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    provider text NOT NULL CHECK (provider IN ('github', 'slack')),
    sealed bytea NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, provider)
);
CREATE TRIGGER user_credentials_updated_at BEFORE UPDATE ON user_credentials FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE user_credentials IS 'Tokens each user granted Ariadna, used only to run the write actions that user approves.';
COMMENT ON COLUMN user_credentials.user_id IS 'User the tokens belong to.';
COMMENT ON COLUMN user_credentials.provider IS 'Service the tokens are for: github or slack.';
COMMENT ON COLUMN user_credentials.sealed IS 'Access token, and refresh token and expiry when the service issues them, as JSON encrypted with CREDENTIALS_KEY.';
COMMENT ON COLUMN user_credentials.updated_at IS 'When the tokens were last stored or refreshed; maintained by a trigger.';
GRANT SELECT, INSERT, UPDATE ON user_credentials TO ariadna_app;

-- migrate:down
DROP TABLE user_credentials;
