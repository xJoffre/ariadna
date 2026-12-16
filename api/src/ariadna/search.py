import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

import psycopg
from litellm.exceptions import (
    APIConnectionError,
    APIError,
    BadGatewayError,
    InternalServerError,
    RateLimitError,
    ServiceUnavailableError,
    Timeout,
)
from psycopg import Connection
from pydantic import BaseModel

from ariadna import audit_db, index_db, llm
from ariadna.accounts import Context
from ariadna.accounts_db import link_google_email
from ariadna.config import DATABASE_URL
from ariadna.index_db import Document, Grantee
from ariadna.indexing import Embedder

SEARCH_STRATEGY = "vector_rerank"
RERANK_CANDIDATES = 20

Reranker = Callable[[str, list[str], int], list[int]]

RERANK_ERRORS = (
    RateLimitError,
    Timeout,
    APIConnectionError,
    APIError,
    ServiceUnavailableError,
    InternalServerError,
    BadGatewayError,
)

logger = logging.getLogger(__name__)


class Hit(BaseModel, frozen=True):
    chunk_id: UUID
    document_id: UUID
    title: str
    url: str
    content: str
    distance: float


def search(
    connection: Connection,
    context: Context,
    query: str,
    k: int,
    embed: Embedder = llm.embed,
    rerank: Reranker = llm.rerank,
) -> list[Hit]:
    vector = embed([query], index_db.embedding_dimensions(connection))[0]
    candidates = [
        Hit(
            chunk_id=row[0],
            document_id=row[1],
            title=row[2],
            url=row[3],
            content=row[4],
            distance=row[5],
        )
        for row in index_db.search_chunks(
            connection,
            context.organization_id,
            context.user_id,
            vector,
            max(k, RERANK_CANDIDATES),
        )
    ]
    if not candidates:
        return []
    try:
        indices = rerank(query, [hit.content for hit in candidates], k)
    except RERANK_ERRORS as error:
        logger.warning("Reranking failed, falling back to vector order: %r", error)
        return candidates[:k]
    return [candidates[index] for index in indices[:k]]


def audited_search(
    connection: Connection, context: Context, query: str, k: int, event: str
) -> list[Hit]:
    hits = search(connection, context, query, k)
    audit_db.record(
        connection,
        context.organization_id,
        context.user_id,
        event,
        {"query": query, "chunk_ids": [str(hit.chunk_id) for hit in hits]},
    )
    return hits


if __name__ == "__main__":
    dimensions = 1024

    def axis(index: int, noise: float = 0.0, at: int = 2) -> list[float]:
        vector = [0.0] * dimensions
        vector[index] = 1.0
        vector[at] = noise
        return vector

    with psycopg.connect(DATABASE_URL) as connection:
        organization_id, other_organization_id = (
            connection.execute(
                "INSERT INTO organizations (name) VALUES (%s) RETURNING id", (name,)
            ).fetchone()[0]
            for name in ("search smoke", "other")
        )
        reader, outsider = (
            connection.execute(
                "INSERT INTO users (email, name, github_user_id)"
                " VALUES (%s, %s, %s) RETURNING id",
                (f"{name}@teselia.example", name, github_id),
            ).fetchone()[0]
            for name, github_id in (("reader", -11), ("outsider", -12))
        )
        connection_id = index_db.upsert_connection(
            connection, organization_id, "github", "1", timedelta(hours=1)
        )
        now = datetime.now(UTC)
        index_db.replace_documents(
            connection,
            organization_id,
            connection_id,
            "1:",
            [Document("1:file:secret.md", "Secret", "https://s", "secreto", now)],
        )
        index_db.replace_access(
            connection,
            organization_id,
            connection_id,
            "1:",
            [Grantee("user", "-11", "reader")],
        )
        index_db.replace_documents(
            connection,
            organization_id,
            connection_id,
            "2:",
            [Document("2:file:public.md", "Public", "https://p", "público", now)],
        )
        index_db.replace_access(
            connection,
            organization_id,
            connection_id,
            "2:",
            [Grantee("public", "public", "public")],
        )
        documents = dict(
            connection.execute(
                "SELECT title, id FROM documents WHERE organization_id = %s",
                (organization_id,),
            ).fetchall()
        )
        index_db.replace_chunks(
            connection,
            documents["Secret"],
            [f"s{i}" for i in range(30)],
            [axis(0, noise=i / 1000) for i in range(30)],
        )
        index_db.replace_chunks(
            connection,
            documents["Public"],
            [f"p{i}" for i in range(5)],
            [axis(1, noise=i / 1000) for i in range(5)],
        )
        query = axis(0)

        def titles(organization: UUID, user: UUID) -> list[str]:
            return [
                row[2]
                for row in index_db.search_chunks(
                    connection, organization, user, query, 5
                )
            ]

        assert titles(organization_id, reader) == ["Secret"] * 5
        assert titles(organization_id, outsider) == ["Public"] * 5
        assert titles(other_organization_id, reader) == []

        def content(organization: UUID, user: UUID, title: str) -> str | None:
            return index_db.document_content(
                connection, organization, user, documents[title]
            )

        assert content(organization_id, reader, "Secret") == "secreto"
        assert content(organization_id, outsider, "Secret") is None
        assert content(organization_id, outsider, "Public") == "público"
        assert content(other_organization_id, reader, "Secret") is None
        connection.execute("SET LOCAL enable_seqscan = off")
        plan = "\n".join(
            row[0]
            for row in connection.execute(
                "EXPLAIN SELECT id FROM chunks ORDER BY embedding <=> %s::vector LIMIT 5",
                (f"[{','.join(map(str, query))}]",),
            )
        )
        assert "chunks_embedding" in plan, plan
        assert titles(organization_id, outsider) == ["Public"] * 5
        drive_id = index_db.upsert_connection(
            connection, organization_id, "google_drive", "drive", timedelta(hours=1)
        )
        for user, email in (
            (reader, "reader@gmail.example"),
            (outsider, "out@gmail.example"),
        ):
            connection.execute(
                "INSERT INTO memberships (organization_id, user_id, role)"
                " VALUES (%s, %s, 'member')",
                (organization_id, user),
            )
            link_google_email(connection, user, email)
            index_db.upsert_drive_account(
                connection, organization_id, drive_id, user, email, b"sealed"
            )
        assert index_db.drive_account(connection, organization_id, drive_id, reader)[
            :2
        ] == (
            "reader@gmail.example",
            b"sealed",
        )
        assert set(
            index_db.drive_account_users(connection, organization_id, drive_id)
        ) == {
            reader,
            outsider,
        }
        group_doc = Document("g1", "Group", "https://g", "grupo", now)
        index_db.upsert_documents(connection, organization_id, drive_id, [group_doc])
        assert index_db.modified_times(connection, drive_id) == {"g1": now}

        def sync(user_email: str, listed: list[str]) -> None:
            index_db.replace_principal_access(
                connection,
                organization_id,
                drive_id,
                Grantee("user", user_email, user_email),
                listed,
            )
            index_db.delete_unshared_documents(connection, drive_id)

        sync("reader@gmail.example", ["g1"])
        sync("out@gmail.example", [])
        group_doc_id = connection.execute(
            "SELECT id FROM documents WHERE connection_id = %s", (drive_id,)
        ).fetchone()[0]
        index_db.replace_chunks(connection, group_doc_id, ["g"], [axis(3)])
        query = axis(3)
        assert titles(organization_id, reader)[0] == "Group"
        assert "Group" not in titles(organization_id, outsider)
        sync("reader@gmail.example", [])
        assert "Group" not in titles(organization_id, reader)
        connection.execute(
            "UPDATE document_access SET confirmed_at = now() - %s"
            " WHERE organization_id = %s",
            (index_db.ACCESS_TTL + timedelta(minutes=1), organization_id),
        )
        query = axis(0)
        assert titles(organization_id, reader) == []
        index_db.replace_access(
            connection,
            organization_id,
            connection_id,
            "1:",
            [Grantee("user", "-11", "reader")],
        )
        assert titles(organization_id, reader)[0] == "Secret"
        connection.rollback()
    print("search smoke: ok")
