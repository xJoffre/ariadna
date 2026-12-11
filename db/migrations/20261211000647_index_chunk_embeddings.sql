-- migrate:up
CREATE INDEX chunks_embedding ON chunks USING hnsw (embedding vector_cosine_ops);
COMMENT ON INDEX chunks_embedding IS 'Approximate nearest-neighbour index for cosine search; iterative scans keep returning k rows when the permission filter discards candidates.';

-- migrate:down
DROP INDEX chunks_embedding;
