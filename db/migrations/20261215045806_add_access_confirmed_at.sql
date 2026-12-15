-- migrate:up
ALTER TABLE document_access ADD COLUMN confirmed_at timestamptz NOT NULL DEFAULT now();
COMMENT ON COLUMN document_access.confirmed_at IS 'Last time a sync confirmed this access at the source; searches ignore access not confirmed within its time to live.';

-- migrate:down
ALTER TABLE document_access DROP COLUMN confirmed_at;
