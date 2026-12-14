-- migrate:up
ALTER TABLE chunks ADD COLUMN search_vector tsvector
    GENERATED ALWAYS AS (to_tsvector('spanish', content)) STORED;
CREATE INDEX chunks_search_vector ON chunks USING gin (search_vector);
COMMENT ON COLUMN chunks.search_vector IS 'Spanish full-text search vector generated from chunk content for lexical ranking.';

-- migrate:down
DROP INDEX chunks_search_vector;
ALTER TABLE chunks DROP COLUMN search_vector;

