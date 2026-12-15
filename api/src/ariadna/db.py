from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID

import psycopg
from psycopg import Connection, pq, sql
from psycopg_pool import ConnectionPool

from ariadna import audit_db, index_db, jobs
from ariadna.accounts_db import link_google_email
from ariadna.config import DATABASE_URL

APP_ROLE = "ariadna_app"

pool = ConnectionPool(DATABASE_URL, open=False)


@contextmanager
def organization_scope(
    connection: Connection, organization_id: UUID
) -> Iterator[Connection]:
    connection.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(APP_ROLE)))
    connection.execute(
        "SELECT set_config('app.organization_id', %s, true)", (str(organization_id),)
    )
    try:
        yield connection
    finally:
        if connection.info.transaction_status == pq.TransactionStatus.INTRANS:
            connection.execute("RESET ROLE")
            connection.execute("SELECT set_config('app.organization_id', '', true)")


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as connection:
        mine, other = (
            connection.execute(
                "INSERT INTO organizations (name) VALUES (%s) RETURNING id", (name,)
            ).fetchone()[0]
            for name in ("rls smoke", "rls other")
        )
        for organization_id in (mine, other):
            connection.execute(
                "INSERT INTO connections (organization_id, source, external_id)"
                " VALUES (%s, 'github', %s)",
                (organization_id, f"rls-{organization_id}"),
            )
        user_id = connection.execute(
            "INSERT INTO users (email, name, github_user_id)"
            " VALUES ('rls@teselia.example', 'RLS', -31) RETURNING id"
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO memberships (organization_id, user_id, role)"
            " VALUES (%s, %s, 'member')",
            (mine, user_id),
        )
        with organization_scope(connection, mine):
            linked = index_db.upsert_connection(
                connection, mine, "google_drive", "drive", index_db.RECONCILE_INTERVAL
            )
            link_google_email(connection, user_id, "rls@gmail.example")
            index_db.upsert_drive_account(
                connection, mine, linked, user_id, "rls@gmail.example", b"sealed"
            )
            jobs.enqueue(connection, mine, "rls", {}, "rls-1")
            audit_db.record(connection, mine, user_id, "query", {})
            assert (
                audit_db.recent_events(
                    connection, user_id, ["query"], timedelta(minutes=1)
                )
                == 1
            )
            assert (
                index_db.search_chunks(connection, mine, user_id, [0.0] * 1024, 5) == []
            )
            seen = connection.execute(
                "SELECT organization_id FROM connections"
            ).fetchall()
            assert seen == [(mine,), (mine,)], seen
            try:
                with connection.transaction():
                    connection.execute(
                        "INSERT INTO connections (organization_id, source, external_id)"
                        " VALUES (%s, 'github', 'rls-forged')",
                        (other,),
                    )
                raise AssertionError("wrote a row for another organization")
            except psycopg.errors.InsufficientPrivilege:
                pass
        connection.execute(
            sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(APP_ROLE))
        )
        unscoped = connection.execute("SELECT count(*) FROM connections").fetchone()[0]
        assert unscoped == 0, unscoped
        connection.rollback()
    print("rls smoke: ok")
