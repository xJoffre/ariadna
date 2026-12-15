-- migrate:up
GRANT SELECT, INSERT ON agent_actions TO ariadna_app;
GRANT UPDATE (status, result) ON agent_actions TO ariadna_app;

-- migrate:down
REVOKE ALL ON agent_actions FROM ariadna_app;
