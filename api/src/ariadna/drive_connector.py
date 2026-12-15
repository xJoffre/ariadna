import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import httpx
import psycopg
from psycopg import Connection

from ariadna import credentials, google, index_db, indexing, jobs
from ariadna.accounts import AccessDenied, Context, hash_token
from ariadna.accounts_db import link_google_email
from ariadna.config import DATABASE_URL
from ariadna.google import GoogleAccount
from ariadna.index_db import Document, DriveAccount, Grantee
from ariadna.jobs import Job

SOURCE = "google_drive"
CONNECTION_EXTERNAL_ID = "drive"
SYNC_CONNECTION = "drive_sync_connection"
SYNC_ACCOUNT = "drive_sync_account"
SYNC_ACCESS = "drive_sync_access"
ACCESS_CHECK_INTERVAL = timedelta(minutes=1)
RENEW_CHANNEL_BEFORE = timedelta(days=1)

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
        account_payload(connection_id, context.user_id),
        f"google:setup:{setup_key}",
    )
    return connection_id


def account_payload(connection_id: UUID, user_id: UUID) -> dict[str, str]:
    return {"connection_id": str(connection_id), "user_id": str(user_id)}


def handle_notification(
    connection: Connection,
    channel_id: UUID,
    token: str | None,
    state: str,
    message: int,
) -> int:
    owner = index_db.drive_channel_owner(connection, channel_id)
    if (
        owner is None
        or token is None
        or not secrets.compare_digest(owner.token_hash, hash_token(token))
    ):
        raise AccessDenied("invalid_signature")
    if state == "sync":
        return 0
    return int(
        jobs.enqueue_unless_waiting(
            connection,
            owner.organization_id,
            SYNC_ACCOUNT,
            account_payload(owner.connection_id, owner.user_id),
            f"google:{channel_id}:{message}",
        )
    )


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
            account_payload(connection_id, user_id),
            f"{job.id}:{user_id}",
        )


def sync_account(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    user_id = UUID(job.payload["user_id"])
    account = index_db.drive_account(
        connection, job.organization_id, connection_id, user_id
    )
    known = index_db.modified_times(connection, connection_id)
    with google.drive_client(credentials.unseal(account.refresh_token)) as client:
        files = list(google.list_files(client))
        documents = [
            document
            for file in files
            if changed(file, known) and (document := drive_document(client, file))
        ]
        keep_watching(connection, connection_id, user_id, account, client)
    index_db.upsert_documents(connection, job.organization_id, connection_id, documents)
    grant_listed(connection, job.organization_id, connection_id, account, files)
    indexing.index_pending(connection, connection_id)


def schedule_access_checks(connection: Connection) -> float | None:
    index_db.queue_due_access_checks(connection, SYNC_ACCESS, ACCESS_CHECK_INTERVAL)
    return index_db.seconds_until_next_access_check(connection)


def sync_access(connection: Connection, job: Job) -> None:
    connection_id = UUID(job.payload["connection_id"])
    user_id = UUID(job.payload["user_id"])
    account = index_db.drive_account(
        connection, job.organization_id, connection_id, user_id
    )
    known = index_db.modified_times(connection, connection_id)
    with google.drive_client(credentials.unseal(account.refresh_token)) as client:
        files = list(google.list_files(client))
    grant_listed(connection, job.organization_id, connection_id, account, files)
    if any(changed(file, known) for file in files):
        jobs.enqueue_unless_waiting(
            connection,
            job.organization_id,
            SYNC_ACCOUNT,
            account_payload(connection_id, user_id),
            f"{job.id}:changed",
        )


def grant_listed(
    connection: Connection,
    organization_id: UUID,
    connection_id: UUID,
    account: DriveAccount,
    files: list[dict[str, Any]],
) -> None:
    index_db.replace_principal_access(
        connection,
        organization_id,
        connection_id,
        Grantee("user", account.google_email, account.google_email),
        [file["id"] for file in files],
    )
    index_db.delete_unshared_documents(connection, connection_id)


def keep_watching(
    connection: Connection,
    connection_id: UUID,
    user_id: UUID,
    account: DriveAccount,
    client: httpx.Client,
) -> None:
    renew_at = datetime.now(UTC) + RENEW_CHANNEL_BEFORE
    if account.channel_expires_at and account.channel_expires_at > renew_at:
        return
    channel_id, token = uuid4(), secrets.token_urlsafe(32)
    try:
        if account.channel_id and account.channel_resource_id:
            google.stop_channel(client, account.channel_id, account.channel_resource_id)
        channel = google.watch_changes(client, channel_id, token)
    except httpx.HTTPError as error:
        logger.warning("Drive changes of %s are not watched: %r", user_id, error)
        return
    index_db.set_drive_channel(
        connection,
        connection_id,
        user_id,
        channel_id,
        hash_token(token),
        channel.resource_id,
        channel.expires_at,
    )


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


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as connection:
        organization_id = connection.execute(
            "INSERT INTO organizations (name) VALUES ('drive smoke') RETURNING id"
        ).fetchone()[0]
        user_id = connection.execute(
            "INSERT INTO users (email, name, github_user_id)"
            " VALUES ('drive@teselia.example', 'Drive', -21) RETURNING id"
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO memberships (organization_id, user_id, role)"
            " VALUES (%s, %s, 'member')",
            (organization_id, user_id),
        )
        connection_id = index_db.upsert_connection(
            connection,
            organization_id,
            SOURCE,
            CONNECTION_EXTERNAL_ID,
            index_db.RECONCILE_INTERVAL,
        )
        index_db.upsert_drive_account(
            connection, organization_id, connection_id, user_id, "d@gmail.example", b"x"
        )
        channel_id = uuid4()
        index_db.set_drive_channel(
            connection,
            connection_id,
            user_id,
            channel_id,
            hash_token("secret"),
            "resource",
            datetime.now(UTC) + google.CHANNEL_TTL,
        )
        for channel, token in (
            (channel_id, None),
            (channel_id, "forged"),
            (uuid4(), "secret"),
        ):
            try:
                handle_notification(connection, channel, token, "change", 2)
                raise AssertionError(f"accepted {channel} with {token!r}")
            except AccessDenied as error:
                assert error.reason == "invalid_signature", error
        assert handle_notification(connection, channel_id, "secret", "sync", 1) == 0
        assert handle_notification(connection, channel_id, "secret", "change", 2) == 1
        assert handle_notification(connection, channel_id, "secret", "change", 3) == 0
        account = index_db.drive_account(
            connection, organization_id, connection_id, user_id
        )
        assert account.channel_id == channel_id, account
        index_db.upsert_drive_account(
            connection, organization_id, connection_id, user_id, "d@gmail.example", b"y"
        )
        account = index_db.drive_account(
            connection, organization_id, connection_id, user_id
        )
        assert account.channel_id is None, account
        for _ in range(2):
            index_db.queue_due_access_checks(
                connection, SYNC_ACCESS, ACCESS_CHECK_INTERVAL
            )
        checks = connection.execute(
            "SELECT count(*) FROM jobs WHERE organization_id = %s AND kind = %s",
            (organization_id, SYNC_ACCESS),
        ).fetchone()[0]
        assert checks == 1, checks
        assert 0 < index_db.seconds_until_next_access_check(connection) <= 60
        connection.rollback()
    print("drive smoke: ok")
