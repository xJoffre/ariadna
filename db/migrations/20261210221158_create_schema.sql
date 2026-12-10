-- migrate:up
CREATE EXTENSION IF NOT EXISTS vector;

CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;
COMMENT ON FUNCTION set_updated_at() IS 'Trigger function that stamps updated_at with the current time on every update.';

CREATE TABLE organizations (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    name text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE organizations IS 'Tenants: each company using Ariadna. Every tenant-scoped row belongs to one.';
COMMENT ON COLUMN organizations.id IS 'Organization identifier.';
COMMENT ON COLUMN organizations.name IS 'Display name of the organization.';
COMMENT ON COLUMN organizations.created_at IS 'When the organization was created.';

CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    email text NOT NULL UNIQUE CHECK (email = lower(email)),
    name text NOT NULL,
    github_user_id bigint UNIQUE,
    google_email text UNIQUE CHECK (google_email = lower(google_email)),
    created_at timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE users IS 'People who sign in to Ariadna. Global, not tenant-scoped: a user joins organizations through memberships.';
COMMENT ON COLUMN users.id IS 'User identifier.';
COMMENT ON COLUMN users.email IS 'Login email, stored in lowercase.';
COMMENT ON COLUMN users.name IS 'Display name.';
COMMENT ON COLUMN users.github_user_id IS 'Numeric GitHub account id, matched against GitHub principals.';
COMMENT ON COLUMN users.google_email IS 'Google account email in lowercase, matched against Google Drive principals.';
COMMENT ON COLUMN users.created_at IS 'When the user was created.';

CREATE TABLE memberships (
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('owner', 'admin', 'member')),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (organization_id, user_id)
);
CREATE INDEX memberships_user_id ON memberships (user_id);
COMMENT ON TABLE memberships IS 'Which users belong to which organization and with what role.';
COMMENT ON COLUMN memberships.organization_id IS 'Organization the user belongs to.';
COMMENT ON COLUMN memberships.user_id IS 'Member user.';
COMMENT ON COLUMN memberships.role IS 'Role inside the organization: owner, admin or member.';
COMMENT ON COLUMN memberships.created_at IS 'When the user joined the organization.';

CREATE TABLE connections (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    source text NOT NULL CHECK (source IN ('github', 'google_drive')),
    external_id text NOT NULL,
    credentials bytea,
    status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'error', 'revoked')),
    sync_cursor text,
    last_synced_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, id),
    UNIQUE (organization_id, source, external_id)
);
CREATE TRIGGER connections_updated_at BEFORE UPDATE ON connections FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE connections IS 'A source an organization has connected (a GitHub App installation or a Google Drive) and its sync state.';
COMMENT ON COLUMN connections.id IS 'Connection identifier.';
COMMENT ON COLUMN connections.organization_id IS 'Organization that owns the connection.';
COMMENT ON COLUMN connections.source IS 'Kind of source: github or google_drive.';
COMMENT ON COLUMN connections.external_id IS 'Identifier of the connection in the source, such as the GitHub installation id.';
COMMENT ON COLUMN connections.credentials IS 'Encrypted credentials for the source, when it needs stored ones.';
COMMENT ON COLUMN connections.status IS 'Sync status: active, error or revoked.';
COMMENT ON COLUMN connections.sync_cursor IS 'Opaque cursor where incremental sync resumes, such as a Drive changes page token.';
COMMENT ON COLUMN connections.last_synced_at IS 'When the last successful sync finished.';
COMMENT ON COLUMN connections.created_at IS 'When the connection was created.';
COMMENT ON COLUMN connections.updated_at IS 'When the connection last changed; maintained by a trigger.';

CREATE TABLE principals (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL,
    connection_id uuid NOT NULL,
    kind text NOT NULL CHECK (kind IN ('user', 'group', 'team', 'domain', 'public')),
    external_id text NOT NULL,
    name text,
    UNIQUE (organization_id, id),
    UNIQUE (connection_id, kind, external_id),
    FOREIGN KEY (organization_id, connection_id) REFERENCES connections (organization_id, id) ON DELETE CASCADE
);
COMMENT ON TABLE principals IS 'Whoever a source grants access to: a user, a group, a GitHub team, a domain or a public link.';
COMMENT ON COLUMN principals.id IS 'Principal identifier.';
COMMENT ON COLUMN principals.organization_id IS 'Organization the principal belongs to.';
COMMENT ON COLUMN principals.connection_id IS 'Connection the principal was read from.';
COMMENT ON COLUMN principals.kind IS 'Kind of principal: user, group, team, domain or public.';
COMMENT ON COLUMN principals.external_id IS 'Identity in the source: GitHub user id, email, team or group id, domain name, or a fixed value for public.';
COMMENT ON COLUMN principals.name IS 'Display name in the source, for humans only.';

CREATE TABLE principal_members (
    organization_id uuid NOT NULL,
    principal_id uuid NOT NULL,
    member_external_id text NOT NULL,
    PRIMARY KEY (principal_id, member_external_id),
    FOREIGN KEY (organization_id, principal_id) REFERENCES principals (organization_id, id) ON DELETE CASCADE
);
COMMENT ON TABLE principal_members IS 'Members of group and team principals, by their identity in the source.';
COMMENT ON COLUMN principal_members.organization_id IS 'Organization the membership belongs to.';
COMMENT ON COLUMN principal_members.principal_id IS 'Group or team principal.';
COMMENT ON COLUMN principal_members.member_external_id IS 'Member identity in the source: GitHub user id or email.';

CREATE TABLE documents (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL,
    connection_id uuid NOT NULL,
    external_id text NOT NULL,
    title text NOT NULL,
    url text NOT NULL,
    content_hash text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    source_modified_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, id),
    UNIQUE (connection_id, external_id),
    FOREIGN KEY (organization_id, connection_id) REFERENCES connections (organization_id, id) ON DELETE CASCADE
);
CREATE TRIGGER documents_updated_at BEFORE UPDATE ON documents FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE documents IS 'Documents indexed from a connection.';
COMMENT ON COLUMN documents.id IS 'Document identifier.';
COMMENT ON COLUMN documents.organization_id IS 'Organization the document belongs to.';
COMMENT ON COLUMN documents.connection_id IS 'Connection the document was read from.';
COMMENT ON COLUMN documents.external_id IS 'Identifier of the document in the source.';
COMMENT ON COLUMN documents.title IS 'Document title, shown in citations.';
COMMENT ON COLUMN documents.url IS 'Link to the document in the source, shown in citations.';
COMMENT ON COLUMN documents.content_hash IS 'SHA-256 of the content in hex; an unchanged hash skips re-chunking.';
COMMENT ON COLUMN documents.source_modified_at IS 'When the document last changed in the source.';
COMMENT ON COLUMN documents.created_at IS 'When the document was first indexed.';
COMMENT ON COLUMN documents.updated_at IS 'When the document row last changed; maintained by a trigger.';

CREATE TABLE document_access (
    organization_id uuid NOT NULL,
    document_id uuid NOT NULL,
    principal_id uuid NOT NULL,
    PRIMARY KEY (document_id, principal_id),
    FOREIGN KEY (organization_id, document_id) REFERENCES documents (organization_id, id) ON DELETE CASCADE,
    FOREIGN KEY (organization_id, principal_id) REFERENCES principals (organization_id, id) ON DELETE CASCADE
);
CREATE INDEX document_access_principal_id ON document_access (principal_id);
COMMENT ON TABLE document_access IS 'Which principals can read each document, as granted by the source.';
COMMENT ON COLUMN document_access.organization_id IS 'Organization of both the document and the principal.';
COMMENT ON COLUMN document_access.document_id IS 'Readable document.';
COMMENT ON COLUMN document_access.principal_id IS 'Principal granted read access.';

CREATE TABLE chunks (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL,
    document_id uuid NOT NULL,
    position integer NOT NULL CHECK (position >= 0),
    content text NOT NULL,
    embedding vector(1024) NOT NULL,
    UNIQUE (document_id, position),
    FOREIGN KEY (organization_id, document_id) REFERENCES documents (organization_id, id) ON DELETE CASCADE
);
COMMENT ON TABLE chunks IS 'Fragments of each document with their embedding, the unit of search.';
COMMENT ON COLUMN chunks.id IS 'Chunk identifier.';
COMMENT ON COLUMN chunks.organization_id IS 'Organization the chunk belongs to.';
COMMENT ON COLUMN chunks.document_id IS 'Document the chunk was cut from.';
COMMENT ON COLUMN chunks.position IS 'Order of the chunk inside its document, from 0.';
COMMENT ON COLUMN chunks.content IS 'Text of the chunk.';
COMMENT ON COLUMN chunks.embedding IS 'Embedding of the content; the embedding model must output 1024 dimensions.';

CREATE TABLE jobs (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    kind text NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}',
    idempotency_key text NOT NULL,
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'done', 'failed')),
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts integer NOT NULL DEFAULT 5 CHECK (max_attempts > 0),
    run_at timestamptz NOT NULL DEFAULT now(),
    last_error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, idempotency_key)
);
CREATE INDEX jobs_queued_run_at ON jobs (run_at) WHERE status = 'queued';
CREATE TRIGGER jobs_updated_at BEFORE UPDATE ON jobs FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE jobs IS 'Ingestion work queue. A worker takes a job with FOR UPDATE SKIP LOCKED and keeps the row locked while it runs.';
COMMENT ON COLUMN jobs.id IS 'Job identifier.';
COMMENT ON COLUMN jobs.organization_id IS 'Organization the job works for.';
COMMENT ON COLUMN jobs.kind IS 'What the job does, which selects its handler.';
COMMENT ON COLUMN jobs.payload IS 'Arguments for the handler.';
COMMENT ON COLUMN jobs.idempotency_key IS 'Key of the event that created the job, such as a webhook delivery id; a repeated event is ignored.';
COMMENT ON COLUMN jobs.status IS 'State: queued, done or failed. A job being processed stays queued and locked by its worker.';
COMMENT ON COLUMN jobs.attempts IS 'How many times the job has been run to the end, with success or with an error.';
COMMENT ON COLUMN jobs.max_attempts IS 'Attempts allowed before the job is marked failed.';
COMMENT ON COLUMN jobs.run_at IS 'Earliest time the job may run; pushed forward on retry.';
COMMENT ON COLUMN jobs.last_error IS 'Error of the last failed attempt.';
COMMENT ON COLUMN jobs.created_at IS 'When the job was queued.';
COMMENT ON COLUMN jobs.updated_at IS 'When the job last changed; maintained by a trigger.';

CREATE TABLE agent_actions (
    id uuid PRIMARY KEY DEFAULT uuidv7(),
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    user_id uuid NOT NULL REFERENCES users,
    tool text NOT NULL,
    arguments jsonb NOT NULL,
    idempotency_key text NOT NULL,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'executed', 'failed')),
    result jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (organization_id, idempotency_key)
);
CREATE TRIGGER agent_actions_updated_at BEFORE UPDATE ON agent_actions FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE agent_actions IS 'Write actions proposed by the agent; none runs without the user approving it.';
COMMENT ON COLUMN agent_actions.id IS 'Action identifier.';
COMMENT ON COLUMN agent_actions.organization_id IS 'Organization the action runs in.';
COMMENT ON COLUMN agent_actions.user_id IS 'User who must approve the action and whose credentials it runs with.';
COMMENT ON COLUMN agent_actions.tool IS 'Write tool to call, such as create_github_issue.';
COMMENT ON COLUMN agent_actions.arguments IS 'Arguments for the tool, as proposed by the agent.';
COMMENT ON COLUMN agent_actions.idempotency_key IS 'Key that keeps a repeated proposal or approval from running the action twice.';
COMMENT ON COLUMN agent_actions.status IS 'State: pending, approved, rejected, executed or failed.';
COMMENT ON COLUMN agent_actions.result IS 'What the tool returned, or the error.';
COMMENT ON COLUMN agent_actions.created_at IS 'When the agent proposed the action.';
COMMENT ON COLUMN agent_actions.updated_at IS 'When the action last changed state; maintained by a trigger.';

CREATE TABLE audit_log (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    organization_id uuid NOT NULL REFERENCES organizations ON DELETE CASCADE,
    user_id uuid REFERENCES users ON DELETE SET NULL,
    event text NOT NULL,
    details jsonb NOT NULL DEFAULT '{}',
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_log_organization_created_at ON audit_log (organization_id, created_at);
COMMENT ON TABLE audit_log IS 'Append-only record of who asked what, what was retrieved and what was executed.';
COMMENT ON COLUMN audit_log.id IS 'Entry number, increasing.';
COMMENT ON COLUMN audit_log.organization_id IS 'Organization the event happened in.';
COMMENT ON COLUMN audit_log.user_id IS 'User behind the event, when there is one.';
COMMENT ON COLUMN audit_log.event IS 'What happened, such as query or action_executed.';
COMMENT ON COLUMN audit_log.details IS 'Event data: question, retrieved chunk ids, tool and result.';
COMMENT ON COLUMN audit_log.created_at IS 'When the event happened.';

-- migrate:down
DROP TABLE audit_log;
DROP TABLE agent_actions;
DROP TABLE jobs;
DROP TABLE chunks;
DROP TABLE document_access;
DROP TABLE documents;
DROP TABLE principal_members;
DROP TABLE principals;
DROP TABLE connections;
DROP TABLE memberships;
DROP TABLE users;
DROP TABLE organizations;
DROP FUNCTION set_updated_at();
DROP EXTENSION vector;
