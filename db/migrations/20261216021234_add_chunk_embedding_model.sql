-- migrate:up
ALTER TABLE chunks ADD COLUMN embedding_model text;
COMMENT ON COLUMN chunks.embedding_model IS 'Embedding model that produced the vector; a chunk with the same text and model reuses it instead of calling the provider again. NULL for chunks indexed before it was recorded.';
CREATE INDEX chunks_reusable ON chunks (organization_id, embedding_model, md5(content));
COMMENT ON INDEX chunks_reusable IS 'Finds an existing vector for the same text and model when indexing.';

-- migrate:down
DROP INDEX chunks_reusable;
ALTER TABLE chunks DROP COLUMN embedding_model;
