-- migrate:up
CREATE TABLE drive_accounts (
    organization_id uuid NOT NULL,
    connection_id uuid NOT NULL,
    user_id uuid NOT NULL,
    google_email text NOT NULL CHECK (google_email = lower(google_email)),
    refresh_token bytea NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (connection_id, user_id),
    FOREIGN KEY (organization_id, connection_id) REFERENCES connections (organization_id, id) ON DELETE CASCADE,
    FOREIGN KEY (organization_id, user_id) REFERENCES memberships (organization_id, user_id) ON DELETE CASCADE
);
CREATE TRIGGER drive_accounts_updated_at BEFORE UPDATE ON drive_accounts FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE drive_accounts IS 'Google accounts that members connected to the organization''s Drive connection; each one is synced with its own view of Drive.';
COMMENT ON COLUMN drive_accounts.organization_id IS 'Organization of the connection and of the member.';
COMMENT ON COLUMN drive_accounts.connection_id IS 'The organization''s Google Drive connection.';
COMMENT ON COLUMN drive_accounts.user_id IS 'Member who connected the account; their documents are the ones this account can see.';
COMMENT ON COLUMN drive_accounts.google_email IS 'Email of the Google account in lowercase, matched against Drive user principals.';
COMMENT ON COLUMN drive_accounts.refresh_token IS 'OAuth refresh token encrypted with the application key; never stored in clear.';
COMMENT ON COLUMN drive_accounts.created_at IS 'When the account was connected.';
COMMENT ON COLUMN drive_accounts.updated_at IS 'When the account last changed; maintained by a trigger.';

-- migrate:down
DROP TABLE drive_accounts;
