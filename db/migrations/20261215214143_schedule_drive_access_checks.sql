-- migrate:up
ALTER TABLE drive_accounts ADD COLUMN next_access_check_at timestamptz NOT NULL DEFAULT now();
COMMENT ON COLUMN drive_accounts.next_access_check_at IS 'When the worker next lists the account files to catch access lost without a Drive notification, such as removal from a group.';

-- migrate:down
ALTER TABLE drive_accounts DROP COLUMN next_access_check_at;
