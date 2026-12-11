-- migrate:up
ALTER TABLE documents ADD COLUMN indexed_hash text;
COMMENT ON COLUMN documents.indexed_hash IS 'content_hash the current chunks were cut from; null or different means the document must be re-chunked. Set it to null to force a reindex.';
CREATE INDEX documents_pending_index ON documents (connection_id) WHERE indexed_hash IS DISTINCT FROM content_hash;

-- migrate:down
DROP INDEX documents_pending_index;
ALTER TABLE documents DROP COLUMN indexed_hash;
