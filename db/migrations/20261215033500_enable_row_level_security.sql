-- migrate:up
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ariadna_app') THEN
        CREATE ROLE ariadna_app NOLOGIN NOBYPASSRLS;
    END IF;
END
$$;
ALTER ROLE ariadna_app NOLOGIN NOBYPASSRLS;
GRANT USAGE ON SCHEMA public TO ariadna_app;
GRANT SELECT ON users, connections, documents, chunks, principals, document_access TO ariadna_app;
GRANT UPDATE (google_email) ON users TO ariadna_app;
GRANT INSERT, UPDATE ON connections, drive_accounts TO ariadna_app;
GRANT SELECT ON drive_accounts TO ariadna_app;
GRANT SELECT, INSERT ON jobs TO ariadna_app;
GRANT INSERT ON audit_log TO ariadna_app;
GRANT USAGE ON SEQUENCE audit_log_id_seq TO ariadna_app;

CREATE FUNCTION current_organization_id() RETURNS uuid LANGUAGE sql STABLE
    AS $$ SELECT NULLIF(current_setting('app.organization_id', true), '')::uuid $$;
COMMENT ON FUNCTION current_organization_id() IS 'Organization of the current request, set per transaction by the application from the session; NULL when none is set.';

ALTER TABLE agent_actions ENABLE ROW LEVEL SECURITY;
CREATE POLICY agent_actions_organization ON agent_actions TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY agent_actions_organization ON agent_actions IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
CREATE POLICY audit_log_organization ON audit_log TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY audit_log_organization ON audit_log IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
CREATE POLICY chunks_organization ON chunks TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY chunks_organization ON chunks IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE connections ENABLE ROW LEVEL SECURITY;
CREATE POLICY connections_organization ON connections TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY connections_organization ON connections IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE document_access ENABLE ROW LEVEL SECURITY;
CREATE POLICY document_access_organization ON document_access TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY document_access_organization ON document_access IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
CREATE POLICY documents_organization ON documents TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY documents_organization ON documents IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE drive_accounts ENABLE ROW LEVEL SECURITY;
CREATE POLICY drive_accounts_organization ON drive_accounts TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY drive_accounts_organization ON drive_accounts IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY jobs_organization ON jobs TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY jobs_organization ON jobs IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
CREATE POLICY memberships_organization ON memberships TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY memberships_organization ON memberships IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE principal_members ENABLE ROW LEVEL SECURITY;
CREATE POLICY principal_members_organization ON principal_members TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY principal_members_organization ON principal_members IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE principals ENABLE ROW LEVEL SECURITY;
CREATE POLICY principals_organization ON principals TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY principals_organization ON principals IS 'Requests only see and write rows of the organization taken from their session.';
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
CREATE POLICY sessions_organization ON sessions TO ariadna_app
    USING (organization_id = current_organization_id())
    WITH CHECK (organization_id = current_organization_id());
COMMENT ON POLICY sessions_organization ON sessions IS 'Requests only see and write rows of the organization taken from their session.';

-- migrate:down
DROP POLICY agent_actions_organization ON agent_actions;
ALTER TABLE agent_actions DISABLE ROW LEVEL SECURITY;
DROP POLICY audit_log_organization ON audit_log;
ALTER TABLE audit_log DISABLE ROW LEVEL SECURITY;
DROP POLICY chunks_organization ON chunks;
ALTER TABLE chunks DISABLE ROW LEVEL SECURITY;
DROP POLICY connections_organization ON connections;
ALTER TABLE connections DISABLE ROW LEVEL SECURITY;
DROP POLICY document_access_organization ON document_access;
ALTER TABLE document_access DISABLE ROW LEVEL SECURITY;
DROP POLICY documents_organization ON documents;
ALTER TABLE documents DISABLE ROW LEVEL SECURITY;
DROP POLICY drive_accounts_organization ON drive_accounts;
ALTER TABLE drive_accounts DISABLE ROW LEVEL SECURITY;
DROP POLICY jobs_organization ON jobs;
ALTER TABLE jobs DISABLE ROW LEVEL SECURITY;
DROP POLICY memberships_organization ON memberships;
ALTER TABLE memberships DISABLE ROW LEVEL SECURITY;
DROP POLICY principal_members_organization ON principal_members;
ALTER TABLE principal_members DISABLE ROW LEVEL SECURITY;
DROP POLICY principals_organization ON principals;
ALTER TABLE principals DISABLE ROW LEVEL SECURITY;
DROP POLICY sessions_organization ON sessions;
ALTER TABLE sessions DISABLE ROW LEVEL SECURITY;
DROP FUNCTION current_organization_id();
REVOKE ALL ON SEQUENCE audit_log_id_seq FROM ariadna_app;
REVOKE UPDATE (google_email) ON users FROM ariadna_app;
REVOKE ALL ON users, connections, documents, chunks, principals, document_access, drive_accounts, jobs, audit_log FROM ariadna_app;
REVOKE USAGE ON SCHEMA public FROM ariadna_app;
