from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from itertools import batched
from uuid import UUID

import psycopg
from psycopg import Connection

from ariadna import index_db, llm
from ariadna.config import DATABASE_URL
from ariadna.index_db import Document
from ariadna.retrieval import chunk_text

EMBEDDING_BATCH_SIZE = 64

Embedder = Callable[[list[str], int], list[list[float]]]


def index_pending(
    connection: Connection, connection_id: UUID, embed: Embedder = llm.embed
) -> int:
    dimensions = index_db.embedding_dimensions(connection)
    pending = index_db.pending_documents(connection, connection_id)
    for document_id, content in pending:
        pieces = [piece for piece in chunk_text(content) if piece.strip()]
        vectors = [
            vector
            for batch in batched(pieces, EMBEDDING_BATCH_SIZE, strict=False)
            for vector in embed(list(batch), dimensions)
        ]
        index_db.replace_chunks(connection, document_id, pieces, vectors)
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

        store("x" * 2000)
        assert index_pending(connection, connection_id, fake_embed) == 1
        assert chunk_positions() == [0, 1, 2], chunk_positions()
        assert index_pending(connection, connection_id, fake_embed) == 0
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
