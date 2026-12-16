from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from itertools import batched
from uuid import UUID

import psycopg
from psycopg import Connection

from ariadna import index_db, llm
from ariadna.config import DATABASE_URL, EMBEDDING_MODEL
from ariadna.index_db import Document
from ariadna.retrieval import chunk_text

EMBEDDING_BATCH_SIZE = 64

Embedder = Callable[[list[str], int], list[list[float]]]


def index_pending(
    connection: Connection,
    connection_id: UUID,
    embed: Embedder = llm.embed,
    model: str = EMBEDDING_MODEL,
) -> int:
    dimensions = index_db.embedding_dimensions(connection)
    pending = index_db.pending_documents(connection, connection_id)
    for document_id, organization_id, content in pending:
        pieces = [piece for piece in chunk_text(content) if piece.strip()]
        known = index_db.known_embeddings(connection, organization_id, model, pieces)
        missing = list(dict.fromkeys(piece for piece in pieces if piece not in known))
        fresh = [
            vector
            for batch in batched(missing, EMBEDDING_BATCH_SIZE, strict=False)
            for vector in embed(list(batch), dimensions)
        ]
        known.update(zip(missing, fresh, strict=True))
        index_db.replace_chunks(
            connection, document_id, pieces, [known[piece] for piece in pieces], model
        )
    return len(pending)


def fake_embed(texts: list[str], dimensions: int) -> list[list[float]]:
    return [[float(len(text) + 1)] + [0.0] * (dimensions - 1) for text in texts]


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as connection:
        organization_id = connection.execute(
            "INSERT INTO organizations (name) VALUES ('indexing smoke') RETURNING id"
        ).fetchone()[0]
        connection_id = index_db.upsert_connection(
            connection, organization_id, "github", "1", timedelta(hours=1)
        )

        def store(content: str) -> None:
            index_db.replace_documents(
                connection,
                organization_id,
                connection_id,
                "7:",
                [Document("7:file:a.md", "A", "https://a", content, datetime.now(UTC))],
            )

        def chunk_positions() -> list[int]:
            return [
                row[0]
                for row in connection.execute(
                    "SELECT c.position FROM chunks c"
                    " JOIN documents d ON d.id = c.document_id"
                    " WHERE d.connection_id = %s ORDER BY c.position",
                    (connection_id,),
                )
            ]

        embedded: list[str] = []

        def counting(texts: list[str], dimensions: int) -> list[list[float]]:
            embedded.extend(texts)
            return fake_embed(texts, dimensions)

        def reindex(model: str = EMBEDDING_MODEL) -> list[str]:
            embedded.clear()
            connection.execute(
                "UPDATE documents SET indexed_hash = NULL WHERE connection_id = %s",
                (connection_id,),
            )
            assert index_pending(connection, connection_id, counting, model) == 1
            return list(embedded)

        store("x" * 2000)
        assert index_pending(connection, connection_id, fake_embed) == 1
        assert chunk_positions() == [0, 1, 2], chunk_positions()
        assert index_pending(connection, connection_id, fake_embed) == 0
        assert reindex() == []
        assert chunk_positions() == [0, 1, 2], chunk_positions()
        assert reindex("other-model") != []
        store("x" * 2000 + "w" * 900)
        embedded.clear()
        assert index_pending(connection, connection_id, counting, "other-model") == 1
        assert embedded and all("w" in text for text in embedded), embedded
        store("y" * 300)
        assert index_pending(connection, connection_id, fake_embed) == 1
        assert chunk_positions() == [0], chunk_positions()
        store("   ")
        assert index_pending(connection, connection_id, fake_embed) == 1
        assert chunk_positions() == [], chunk_positions()
        store("z" * 900)
        index_pending(connection, connection_id, fake_embed)
        index_db.replace_documents(connection, organization_id, connection_id, "7:", [])
        assert chunk_positions() == [], chunk_positions()
        connection.rollback()
    print("indexing smoke: ok")
