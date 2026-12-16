import contextlib
from datetime import datetime
from typing import Any
from uuid import UUID

import psycopg
from psycopg import Connection

from ariadna import accounts, credentials
from ariadna.accounts import AccessDenied, Membership, Session
from ariadna.config import DATABASE_URL


def link_google_email(connection: Connection, user_id: UUID, google_email: str) -> None:
    try:
        with connection.transaction():
            connection.execute(
                "UPDATE users SET google_email = %s WHERE id = %s",
                (google_email, user_id),
            )
    except psycopg.errors.UniqueViolation as error:
        raise AccessDenied("google_account_in_use") from error


def ensure_github_user(
    connection: Connection, github_user_id: int, login: str, name: str
) -> UUID:
    connection.execute(
        "INSERT INTO users (email, name, github_user_id) VALUES (%s, %s, %s)"
        " ON CONFLICT (github_user_id) DO NOTHING",
        (
            f"{github_user_id}+{login.lower()}@users.noreply.github.com",
            name,
            github_user_id,
        ),
    )
    return connection.execute(
        "SELECT id FROM users WHERE github_user_id = %s", (github_user_id,)
    ).fetchone()[0]


def owned_organization(
    connection: Connection, name: str, owner_id: UUID
) -> UUID | None:
    row = connection.execute(
        """
        SELECT o.id FROM organizations o
        JOIN memberships m ON m.organization_id = o.id
        WHERE o.name = %s AND m.user_id = %s AND m.role = 'owner'
        ORDER BY o.created_at LIMIT 1
        """,
        (name, owner_id),
    ).fetchone()
    return None if row is None else row[0]


def add_member(
    connection: Connection, organization_id: UUID, user_id: UUID, role: str
) -> None:
    connection.execute(
        "INSERT INTO memberships (organization_id, user_id, role) VALUES (%s, %s, %s)"
        " ON CONFLICT (organization_id, user_id) DO NOTHING",
        (organization_id, user_id, role),
    )


class PostgresAccountStore:
    def __init__(self, connection: Connection) -> None:
        self.connection = connection

    def upsert_github_user(self, github_user_id: int, email: str, name: str) -> UUID:
        return self.connection.execute(
            """
            INSERT INTO users (email, name, github_user_id) VALUES (%s, %s, %s)
            ON CONFLICT (github_user_id)
            DO UPDATE SET email = EXCLUDED.email, name = EXCLUDED.name
            RETURNING id
            """,
            (email, name, github_user_id),
        ).fetchone()[0]

    def save_credentials(
        self, user_id: UUID, provider: str, tokens: dict[str, Any]
    ) -> None:
        credentials.save(self.connection, user_id, provider, tokens)

    def user_id_by_email(self, email: str) -> UUID | None:
        row = self.connection.execute(
            "SELECT id FROM users WHERE email = %s", (email,)
        ).fetchone()
        return None if row is None else row[0]

    def create_session(
        self, token_hash: bytes, user_id: UUID, expires_at: datetime
    ) -> None:
        self.connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
            (token_hash, user_id, expires_at),
        )

    def find_session(self, token_hash: bytes) -> Session | None:
        row = self.connection.execute(
            """
            SELECT s.user_id, u.github_user_id, s.organization_id, m.role
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            LEFT JOIN memberships m
              ON m.organization_id = s.organization_id AND m.user_id = s.user_id
            WHERE s.token_hash = %s AND s.expires_at > now()
            """,
            (token_hash,),
        ).fetchone()
        if row is None:
            return None
        return Session(
            user_id=row[0], github_user_id=row[1], organization_id=row[2], role=row[3]
        )

    def set_session_organization(
        self, token_hash: bytes, organization_id: UUID
    ) -> None:
        self.connection.execute(
            "UPDATE sessions SET organization_id = %s WHERE token_hash = %s",
            (organization_id, token_hash),
        )

    def delete_session(self, token_hash: bytes) -> None:
        self.connection.execute(
            "DELETE FROM sessions WHERE token_hash = %s", (token_hash,)
        )

    def memberships(self, user_id: UUID) -> list[Membership]:
        rows = self.connection.execute(
            """
            SELECT m.organization_id, o.name, m.role
            FROM memberships m JOIN organizations o ON o.id = m.organization_id
            WHERE m.user_id = %s
            ORDER BY o.name
            """,
            (user_id,),
        ).fetchall()
        return [
            Membership(organization_id=row[0], name=row[1], role=row[2]) for row in rows
        ]

    def create_organization(self, name: str, owner_id: UUID) -> UUID:
        organization_id = self.connection.execute(
            "INSERT INTO organizations (name) VALUES (%s) RETURNING id", (name,)
        ).fetchone()[0]
        self.connection.execute(
            "INSERT INTO memberships (organization_id, user_id, role)"
            " VALUES (%s, %s, 'owner')",
            (organization_id, owner_id),
        )
        return organization_id


if __name__ == "__main__":
    with psycopg.connect(DATABASE_URL) as connection:
        store = PostgresAccountStore(connection)
        token = accounts.sign_in(store, -1, "smoke@teselia.example", "Smoke")
        organizations = [
            accounts.create_organization(store, token, name) for name in ("A", "B")
        ]
        for organization_id in organizations:
            accounts.select_organization(store, token, organization_id)
            context = accounts.current_context(store, token)
            assert context.organization_id == organization_id, context
        stranger = accounts.sign_in(store, -2, "stranger@teselia.example", "Stranger")
        foreign = accounts.create_organization(store, stranger, "C")
        try:
            accounts.select_organization(store, token, foreign)
            raise AssertionError("selected an organization without membership")
        except AccessDenied as error:
            assert error.reason == "not_a_member", error
        with (
            contextlib.suppress(psycopg.errors.ForeignKeyViolation),
            connection.transaction(),
        ):
            store.set_session_organization(accounts.hash_token(token), foreign)
            raise AssertionError("the database accepted a foreign organization")
        accounts.sign_out(store, token)
        assert store.find_session(accounts.hash_token(token)) is None
        connection.rollback()
    print("accounts smoke: ok")
