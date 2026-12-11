import logging
from datetime import datetime
from typing import Any
from uuid import UUID

import httpx
from psycopg import Connection

from ariadna import credentials, google, index_db, indexing, jobs
from ariadna.accounts import Context
from ariadna.accounts_db import link_google_email
from ariadna.google import GoogleAccount
from ariadna.index_db import Document, Grantee
from ariadna.jobs import Job

SOURCE = "google_drive"
CONNECTION_EXTERNAL_ID = "drive"
SYNC_CONNECTION = "drive_sync_connection"
SYNC_ACCOUNT = "drive_sync_account"

logger = logging.getLogger(__name__)


def connect(
    connection: Connection, context: Context, account: GoogleAccount, setup_key: str
) -> UUID:
    link_google_email(connection, context.user_id, account.email)
    connection_id = index_db.upsert_connection(
        connection,
        context.organization_id,
        SOURCE,
        CONNECTION_EXTERNAL_ID,
        index_db.RECONCILE_INTERVAL,
    )
    index_db.upsert_drive_account(
        connection,
        context.organization_id,
        connection_id,
        context.user_id,
        account.email,
        credentials.seal(account.refresh_token),
    )
    jobs.enqueue(
        connection,
        context.organization_id,
        SYNC_ACCOUNT,
        {"connection_id": str(connection_id), "user_id": str(context.user_id)},
        f"google:setup:{setup_key}",
    )
    return connection_id


def schedule_reconciliations(connection: Connection) -> float | None:
    index_db.queue_due_reconciliations(
        connection, SOURCE, SYNC_CONNECTION, index_db.RECONCILE_INTERVAL
    )
    return index_db.seconds_until_next_reconciliation(connection, SOURCE)


def sync_connection(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    for user_id in index_db.drive_account_users(
        connection, job.organization_id, connection_id
    ):
        jobs.enqueue(
            connection,
            job.organization_id,
            SYNC_ACCOUNT,
            {"connection_id": str(connection_id), "user_id": str(user_id)},
            f"{job.id}:{user_id}",
        )


def sync_account(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    email, refresh_token = index_db.drive_account(
        connection, job.organization_id, connection_id, UUID(job.payload["user_id"])
    )
    known = index_db.modified_times(connection, connection_id)
    with google.drive_client(credentials.unseal(refresh_token)) as client:
        files = list(google.list_files(client))
        documents = [
            document
            for file in files
            if changed(file, known) and (document := drive_document(client, file))
        ]
    index_db.upsert_documents(connection, job.organization_id, connection_id, documents)
    index_db.replace_principal_access(
        connection,
        job.organization_id,
        connection_id,
        Grantee("user", email, email),
        [file["id"] for file in files],
    )
    index_db.delete_unshared_documents(connection, connection_id)
    indexing.index_pending(connection, connection_id)


def changed(file: dict[str, Any], known: dict[str, datetime]) -> bool:
    return known.get(file["id"]) != datetime.fromisoformat(file["modifiedTime"])


def drive_document(client: httpx.Client, file: dict[str, Any]) -> Document | None:
    try:
        text = google.file_text(client, file)
    except httpx.HTTPError as error:
        logger.warning(
            "skipped Drive file %s until the next sync: %r", file["id"], error
        )
        return None
    return Document(
        file["id"],
        file["name"],
        file["webViewLink"],
        text,
        datetime.fromisoformat(file["modifiedTime"]),
    )
