-- migrate:up
ALTER TABLE documents DROP COLUMN content_hash;
ALTER TABLE documents ADD COLUMN content text NOT NULL;
ALTER TABLE documents ADD COLUMN content_hash text NOT NULL
    GENERATED ALWAYS AS (md5(content)) STORED;
COMMENT ON COLUMN documents.content IS 'Full text of the document as read from the source; chunks are cut from it.';
COMMENT ON COLUMN documents.content_hash IS 'MD5 of the content, computed by the database to detect changes; an unchanged hash skips re-chunking.';

-- migrate:down
ALTER TABLE documents DROP COLUMN content_hash;
ALTER TABLE documents DROP COLUMN content;
ALTER TABLE documents ADD COLUMN content_hash text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$');
COMMENT ON COLUMN documents.content_hash IS 'SHA-256 of the content in hex; an unchanged hash skips re-chunking.';
