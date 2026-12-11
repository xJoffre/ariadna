-- migrate:up
ALTER TABLE connections ADD COLUMN next_reconcile_at timestamptz NOT NULL DEFAULT now();
COMMENT ON COLUMN connections.next_reconcile_at IS 'When the worker must next compare the source listing with the index; moved forward each time a reconciliation is queued.';

-- migrate:down
ALTER TABLE connections DROP COLUMN next_reconcile_at;
