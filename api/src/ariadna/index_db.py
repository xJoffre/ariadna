import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import NamedTuple
from uuid import UUID

import psycopg
from psycopg import Connection

from ariadna.config import DATABASE_URL


class Document(NamedTuple):
    external_id: str
    title: str
    url: str
    content: str
    modified_at: datetime


RECONCILE_INTERVAL = timedelta(hours=1)
ACCESS_TTL = timedelta(hours=2)


class DriveAccount(NamedTuple):
    google_email: str
    refresh_token: bytes
    channel_id: UUID | None
    channel_resource_id: str | None
    channel_expires_at: datetime | None


class ChannelOwner(NamedTuple):
    organization_id: UUID
    connection_id: UUID
    user_id: UUID
    token_hash: bytes


class Grantee(NamedTuple):
    kind: str
    external_id: str
    name: str


def upsert_connection(
    connection: Connection,
    organization_id: UUID,
    source: str,
    external_id: str,
    reconcile_after: timedelta,
) -> UUID:
    return connection.execute(
        """
        INSERT INTO connections
            (organization_id, source, external_id, next_reconcile_at)
        VALUES (%s, %s, %s, now() + %s)
        ON CONFLICT (organization_id, source, external_id)
        DO UPDATE SET status = 'active', next_reconcile_at = EXCLUDED.next_reconcile_at
        RETURNING id
        """,
        (organization_id, source, external_id, reconcile_after),
    ).fetchone()[0]


def queue_due_reconciliations(
    connection: Connection, source: str, kind: str, interval: timedelta
) -> None:
    connection.execute(
        """
        WITH due AS (
            UPDATE connections SET next_reconcile_at = now() + %(interval)s
            WHERE source = %(source)s AND status = 'active'
              AND next_reconcile_at <= now()
            RETURNING id, organization_id
        )
        INSERT INTO jobs (organization_id, kind, payload, idempotency_key)
        SELECT organization_id, %(kind)s, jsonb_build_object('connection_id', id::text),
               'reconcile:' || id || ':' || floor(extract(epoch FROM now()))::bigint
        FROM due
        ON CONFLICT (organization_id, idempotency_key) DO NOTHING
        """,
        {"interval": interval, "source": source, "kind": kind},
    )


def seconds_until_next_reconciliation(
    connection: Connection, source: str
) -> float | None:
    seconds = connection.execute(
        "SELECT extract(epoch FROM min(next_reconcile_at) - now()) FROM connections"
        " WHERE source = %s AND status = 'active'",
        (source,),
    ).fetchone()[0]
    return None if seconds is None else max(float(seconds), 0.0)


def queue_due_access_checks(
    connection: Connection, kind: str, interval: timedelta
) -> None:
    connection.execute(
        """
        WITH due AS (
            UPDATE drive_accounts SET next_access_check_at = now() + %(interval)s
            WHERE next_access_check_at <= now()
            RETURNING organization_id, connection_id, user_id
        )
        INSERT INTO jobs (organization_id, kind, payload, idempotency_key)
        SELECT organization_id, %(kind)s,
               jsonb_build_object(
                   'connection_id', connection_id::text, 'user_id', user_id::text
               ),
               'access:' || user_id || ':' || floor(extract(epoch FROM now()))::bigint
        FROM due
        ON CONFLICT (organization_id, idempotency_key) DO NOTHING
        """,
        {"interval": interval, "kind": kind},
    )


def seconds_until_next_access_check(connection: Connection) -> float | None:
    seconds = connection.execute(
        "SELECT extract(epoch FROM min(next_access_check_at) - now())"
        " FROM drive_accounts"
    ).fetchone()[0]
    return None if seconds is None else max(float(seconds), 0.0)


def delete_documents_outside(
    connection: Connection, connection_id: UUID, prefixes: list[str]
) -> None:
    connection.execute(
        """
        DELETE FROM documents AS document
        WHERE document.connection_id = %s
          AND NOT EXISTS (
            SELECT 1 FROM unnest(%s::text[]) AS prefix
            WHERE starts_with(document.external_id, prefix)
          )
        """,
        (connection_id, prefixes),
    )


def active_connections(
    connection: Connection, source: str, external_id: str
) -> list[tuple[UUID, UUID]]:
    return connection.execute(
        "SELECT organization_id, id FROM connections"
        " WHERE source = %s AND external_id = %s AND status = 'active'",
        (source, external_id),
    ).fetchall()


def revoke_connection(connection: Connection, connection_id: UUID) -> None:
    connection.execute(
        "UPDATE connections SET status = 'revoked' WHERE id = %s", (connection_id,)
    )
    connection.execute(
        "DELETE FROM documents WHERE connection_id = %s", (connection_id,)
    )
    connection.execute(
        "DELETE FROM principals WHERE connection_id = %s", (connection_id,)
    )


def connection_external_id(
    connection: Connection, organization_id: UUID, connection_id: UUID
) -> str:
    row = connection.execute(
        "SELECT external_id FROM connections WHERE id = %s AND organization_id = %s",
        (connection_id, organization_id),
    ).fetchone()
    if row is None:
        raise LookupError(
            f"connection {connection_id} not found in organization {organization_id}"
        )
    return row[0]


def replace_documents(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    prefix: str,
    documents: list[Document],
) -> None:
    upsert_documents(connection, organization_id, connection_id, documents)
    connection.execute(
        """
        DELETE FROM documents
        WHERE connection_id = %s AND starts_with(external_id, %s)
          AND NOT external_id = ANY(%s)
        """,
        (connection_id, prefix, [document.external_id for document in documents]),
    )


def upsert_documents(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    documents: list[Document],
) -> None:
    with connection.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO documents
                (organization_id, connection_id, external_id, title, url, content,
                 source_modified_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (connection_id, external_id) DO UPDATE SET
                title = EXCLUDED.title,
                url = EXCLUDED.url,
                content = EXCLUDED.content,
                source_modified_at = EXCLUDED.source_modified_at
            WHERE (documents.title, documents.url, documents.content,
                   documents.source_modified_at)
                IS DISTINCT FROM (EXCLUDED.title, EXCLUDED.url, EXCLUDED.content,
                                  EXCLUDED.source_modified_at)
            """,
            [(organization_id, connection_id, *document) for document in documents],
        )


def modified_times(connection: Connection, connection_id: UUID) -> dict[str, datetime]:
    return dict(
        connection.execute(
            "SELECT external_id, source_modified_at FROM documents"
            " WHERE connection_id = %s",
            (connection_id,),
        ).fetchall()
    )


def delete_unshared_documents(connection: Connection, connection_id: UUID) -> None:
    connection.execute(
        """
        DELETE FROM documents AS document
        WHERE document.connection_id = %s
          AND NOT EXISTS (
            SELECT 1 FROM document_access AS access
            WHERE access.document_id = document.id
          )
        """,
        (connection_id,),
    )


def upsert_drive_account(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    user_id: UUID,
    google_email: str,
    refresh_token: bytes,
) -> None:
    connection.execute(
        """
        INSERT INTO drive_accounts
            (organization_id, connection_id, user_id, google_email, refresh_token)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (connection_id, user_id) DO UPDATE SET
            google_email = EXCLUDED.google_email,
            refresh_token = EXCLUDED.refresh_token,
            channel_id = NULL,
            channel_token_hash = NULL,
            channel_resource_id = NULL,
            channel_expires_at = NULL
        """,
        (organization_id, connection_id, user_id, google_email, refresh_token),
    )


def drive_account(
    connection: Connection, organization_id: UUID, connection_id: UUID, user_id: UUID
) -> DriveAccount:
    row = connection.execute(
        """
        SELECT google_email, refresh_token, channel_id, channel_resource_id,
               channel_expires_at
        FROM drive_accounts
        WHERE organization_id = %s AND connection_id = %s AND user_id = %s
        """,
        (organization_id, connection_id, user_id),
    ).fetchone()
    if row is None:
        raise LookupError(f"no Drive account for user {user_id} in {connection_id}")
    return DriveAccount(row[0], bytes(row[1]), *row[2:])


def set_drive_channel(
    connection: Connection,
    connection_id: UUID,
    user_id: UUID,
    channel_id: UUID,
    token_hash: bytes,
    resource_id: str,
    expires_at: datetime,
) -> None:
    connection.execute(
        """
        UPDATE drive_accounts SET channel_id = %s, channel_token_hash = %s,
            channel_resource_id = %s, channel_expires_at = %s
        WHERE connection_id = %s AND user_id = %s
        """,
        (channel_id, token_hash, resource_id, expires_at, connection_id, user_id),
    )


def drive_channel_owner(
    connection: Connection, channel_id: UUID
) -> ChannelOwner | None:
    row = connection.execute(
        "SELECT organization_id, connection_id, user_id, channel_token_hash"
        " FROM drive_accounts WHERE channel_id = %s",
        (channel_id,),
    ).fetchone()
    return None if row is None else ChannelOwner(*row[:3], bytes(row[3]))


def drive_account_users(
    connection: Connection, organization_id: UUID, connection_id: UUID
) -> list[UUID]:
    return [
        row[0]
        for row in connection.execute(
            "SELECT user_id FROM drive_accounts"
            " WHERE organization_id = %s AND connection_id = %s",
            (organization_id, connection_id),
        )
    ]


READABLE = """EXISTS (
            SELECT 1
            FROM document_access AS access
            JOIN principals AS principal ON principal.id = access.principal_id
            JOIN connections AS source ON source.id = principal.connection_id
            JOIN users AS reader ON reader.id = %(user_id)s
            WHERE access.document_id = {document}
              AND access.confirmed_at > now() - %(access_ttl)s
              AND (principal.kind = 'public'
                   OR (principal.kind = 'user' AND source.source = 'github'
                       AND principal.external_id = reader.github_user_id::text)
                   OR (principal.kind = 'user' AND source.source = 'google_drive'
                       AND principal.external_id = reader.google_email))
          )"""


def document_content(
    connection: Connection, organization_id: UUID, user_id: UUID, document_id: UUID
) -> str | None:
    row = connection.execute(
        f"""
        SELECT document.content FROM documents AS document
        WHERE document.id = %(document_id)s
          AND document.organization_id = %(organization_id)s
          AND {READABLE.format(document="document.id")}
        """,
        {
            "document_id": document_id,
            "organization_id": organization_id,
            "user_id": user_id,
            "access_ttl": ACCESS_TTL,
        },
    ).fetchone()
    return None if row is None else row[0]


def embedding_dimensions(connection: Connection) -> int:
    return connection.execute(
        "SELECT atttypmod FROM pg_attribute"
        " WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'"
    ).fetchone()[0]


def pending_documents(
    connection: Connection, connection_id: UUID
) -> list[tuple[UUID, UUID, str]]:
    return connection.execute(
        """
        SELECT id, organization_id, content FROM documents
        WHERE connection_id = %s AND indexed_hash IS DISTINCT FROM content_hash
        ORDER BY id
        """,
        (connection_id,),
    ).fetchall()


def known_embeddings(
    connection: Connection, organization_id: UUID, model: str, pieces: list[str]
) -> dict[str, list[float]]:
    rows = connection.execute(
        """
        SELECT DISTINCT ON (content) content, embedding::text FROM chunks
        WHERE organization_id = %s AND embedding_model = %s AND md5(content) = ANY(%s)
        """,
        (
            organization_id,
            model,
            [hashlib.md5(piece.encode()).hexdigest() for piece in set(pieces)],
        ),
    ).fetchall()
    return {content: json.loads(vector) for content, vector in rows}


def replace_chunks(
    connection: Connection,
    document_id: UUID,
    pieces: list[str],
    vectors: list[list[float]],
    model: str,
) -> None:
    connection.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
    with connection.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO chunks
                (organization_id, document_id, position, content, embedding, embedding_model)
            SELECT organization_id, id, %s, %s, %s::vector, %s FROM documents WHERE id = %s
            """,
            [
                (
                    position,
                    piece,
                    f"[{','.join(map(str, vector))}]",
                    model,
                    document_id,
                )
                for position, (piece, vector) in enumerate(
                    zip(pieces, vectors, strict=True)
                )
            ],
        )
    connection.execute(
        "UPDATE documents SET indexed_hash = content_hash WHERE id = %s",
        (document_id,),
    )


def search_chunks(
    connection: Connection,
    organization_id: UUID,
    user_id: UUID,
    vector: list[float],
    k: int,
) -> list[tuple[UUID, UUID, str, str, str, float]]:
    return connection.execute(
        f"""
        SELECT chunk.id, document.id, document.title, document.url, chunk.content,
               chunk.embedding <=> %(vector)s::vector
        FROM chunks AS chunk
        JOIN documents AS document ON document.id = chunk.document_id
        WHERE chunk.organization_id = %(organization_id)s
          AND {READABLE.format(document="chunk.document_id")}
        ORDER BY chunk.embedding <=> %(vector)s::vector
        LIMIT %(k)s
        """,
        {
            "organization_id": organization_id,
            "user_id": user_id,
            "vector": f"[{','.join(map(str, vector))}]",
            "k": k,
            "access_ttl": ACCESS_TTL,
        },
    ).fetchall()


def upsert_principal(
    connection: Connection, organization_id: UUID, connection_id: UUID, grantee: Grantee
) -> UUID:
    return connection.execute(
        """
        INSERT INTO principals (organization_id, connection_id, kind, external_id, name)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (connection_id, kind, external_id)
        DO UPDATE SET name = EXCLUDED.name
        RETURNING id
        """,
        (organization_id, connection_id, *grantee),
    ).fetchone()[0]


def replace_principal_access(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    grantee: Grantee,
    external_ids: list[str],
) -> None:
    principal_id = upsert_principal(connection, organization_id, connection_id, grantee)
    connection.execute(
        """
        DELETE FROM document_access AS access USING documents AS document
        WHERE access.document_id = document.id AND access.principal_id = %s
          AND document.connection_id = %s AND NOT document.external_id = ANY(%s)
        """,
        (principal_id, connection_id, external_ids),
    )
    connection.execute(
        """
        INSERT INTO document_access (organization_id, document_id, principal_id)
        SELECT document.organization_id, document.id, %s
        FROM documents AS document
        WHERE document.connection_id = %s AND document.external_id = ANY(%s)
        ON CONFLICT (document_id, principal_id) DO UPDATE SET confirmed_at = now()
        """,
        (principal_id, connection_id, external_ids),
    )


def replace_access(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    prefix: str,
    grantees: list[Grantee],
) -> None:
    principal_ids = [
        upsert_principal(connection, organization_id, connection_id, grantee)
        for grantee in grantees
    ]
    connection.execute(
        """
        DELETE FROM document_access AS access USING documents AS document
        WHERE access.document_id = document.id
          AND document.connection_id = %s AND starts_with(document.external_id, %s)
        """,
        (connection_id, prefix),
    )
    connection.execute(
        """
        INSERT INTO document_access (organization_id, document_id, principal_id)
        SELECT document.organization_id, document.id, principal_id
        FROM documents AS document, unnest(%s::uuid[]) AS principal_id
        WHERE document.connection_id = %s AND starts_with(document.external_id, %s)
        """,
        (principal_ids, connection_id, prefix),
    )


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as connection:
        organization_id = connection.execute(
            "INSERT INTO organizations (name) VALUES ('index smoke') RETURNING id"
        ).fetchone()[0]
        connection_id = upsert_connection(
            connection, organization_id, "github", "1", timedelta(hours=-1)
        )
        now = datetime.now(UTC)
        documents = [
            Document("7:file:a.md", "A", "https://a", "uno", now),
            Document("7:file:b.md", "B", "https://b", "dos", now),
            Document("8:file:c.md", "C", "https://c", "tres", now),
        ]
        replace_documents(
            connection, organization_id, connection_id, "7:", documents[:2]
        )
        replace_documents(
            connection, organization_id, connection_id, "8:", documents[2:]
        )
        replace_access(
            connection,
            organization_id,
            connection_id,
            "7:",
            [Grantee("user", "11", "ana")],
        )
        replace_documents(
            connection, organization_id, connection_id, "7:", documents[:1]
        )
        rows = connection.execute(
            """
            SELECT d.external_id, d.content_hash = md5('uno'),
                   array_agg(p.external_id) FILTER (WHERE p.id IS NOT NULL)
            FROM documents d
            LEFT JOIN document_access a ON a.document_id = d.id
            LEFT JOIN principals p ON p.id = a.principal_id
            WHERE d.organization_id = %s
            GROUP BY d.external_id, d.content_hash ORDER BY d.external_id
            """,
            (organization_id,),
        ).fetchall()
        assert rows == [("7:file:a.md", True, ["11"]), ("8:file:c.md", False, None)], (
            rows
        )
        assert active_connections(connection, "github", "1") == [
            (organization_id, connection_id)
        ]
        queue_due_reconciliations(
            connection, "github", "github_sync_installation", timedelta(hours=1)
        )
        queue_due_reconciliations(
            connection, "github", "github_sync_installation", timedelta(hours=1)
        )
        queued = connection.execute(
            "SELECT count(*) FROM jobs WHERE organization_id = %s"
            " AND kind = 'github_sync_installation'",
            (organization_id,),
        ).fetchone()[0]
        assert queued == 1, queued
        assert 3500 < seconds_until_next_reconciliation(connection, "github") <= 3600
        delete_documents_outside(connection, connection_id, ["8:"])
        survivors = connection.execute(
            "SELECT external_id FROM documents WHERE connection_id = %s",
            (connection_id,),
        ).fetchall()
        assert survivors == [("8:file:c.md",)], survivors
        revoke_connection(connection, connection_id)
        assert active_connections(connection, "github", "1") == []
        remaining = connection.execute(
            "SELECT count(*) FROM documents WHERE connection_id = %s", (connection_id,)
        ).fetchone()[0]
        assert remaining == 0, remaining
        connection.rollback()
    print("index smoke: ok")
