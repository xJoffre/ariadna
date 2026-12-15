-- migrate:up
GRANT SELECT ON audit_log TO ariadna_app;

-- migrate:down
REVOKE SELECT ON audit_log FROM ariadna_app;
