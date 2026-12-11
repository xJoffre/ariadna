-- migrate:up
ALTER TABLE drive_accounts
    ADD COLUMN channel_id uuid UNIQUE,
    ADD COLUMN channel_token_hash bytea,
    ADD COLUMN channel_resource_id text,
    ADD COLUMN channel_expires_at timestamptz,
    ADD CONSTRAINT drive_accounts_channel_complete
        CHECK (num_nulls(channel_id, channel_token_hash, channel_resource_id, channel_expires_at) IN (0, 4));
COMMENT ON COLUMN drive_accounts.channel_id IS 'Id of the Drive push channel that notifies changes of this account; echoed in X-Goog-Channel-ID.';
COMMENT ON COLUMN drive_accounts.channel_token_hash IS 'SHA-256 of the secret token Google echoes in X-Goog-Channel-Token, used to authenticate notifications.';
COMMENT ON COLUMN drive_accounts.channel_resource_id IS 'Opaque id Google gives the watched resource; needed to stop the channel.';
COMMENT ON COLUMN drive_accounts.channel_expires_at IS 'When Google stops sending notifications on the channel; the sync renews it before then.';

-- migrate:down
ALTER TABLE drive_accounts
    DROP CONSTRAINT drive_accounts_channel_complete,
    DROP COLUMN channel_id,
    DROP COLUMN channel_token_hash,
    DROP COLUMN channel_resource_id,
    DROP COLUMN channel_expires_at;
