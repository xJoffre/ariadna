import secrets
from datetime import timedelta

import psycopg
from psycopg import Connection

from ariadna.accounts import Context, hash_token
from ariadna.config import DATABASE_URL

TOKEN_TTL = timedelta(days=90)
TOKEN_PREFIX = "ariadna_"


def issue(connection: Connection, context: Context) -> str:
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    connection.execute(
        "INSERT INTO mcp_tokens (token_hash, organization_id, user_id, expires_at)"
        " VALUES (%s, %s, %s, now() + %s)",
        (hash_token(token), context.organization_id, context.user_id, TOKEN_TTL),
    )
    return token


def context_for(connection: Connection, token: str) -> Context | None:
    row = connection.execute(
        """
        SELECT token.user_id, account.github_user_id, token.organization_id, member.role
        FROM mcp_tokens AS token
        JOIN users AS account ON account.id = token.user_id
        JOIN memberships AS member
          ON member.user_id = token.user_id
         AND member.organization_id = token.organization_id
        WHERE token.token_hash = %s AND token.expires_at > now()
        """,
        (hash_token(token),),
    ).fetchone()
    if row is None:
        return None
    return Context(
        user_id=row[0], github_user_id=row[1], organization_id=row[2], role=row[3]
    )


if __name__ == "__main__":
    from ariadna.db import organization_scope

    with psycopg.connect(DATABASE_URL) as connection:
        organization_id = connection.execute(
            "INSERT INTO organizations (name) VALUES ('mcp smoke') RETURNING id"
        ).fetchone()[0]
        member, leaver = (
            connection.execute(
                "INSERT INTO users (email, name, github_user_id)"
                " VALUES (%s, 'MCP', %s) RETURNING id",
                (f"mcp{number}@teselia.example", -360 - number),
            ).fetchone()[0]
            for number in (1, 2)
        )
        for user_id in (member, leaver):
            connection.execute(
                "INSERT INTO memberships (organization_id, user_id, role)"
                " VALUES (%s, %s, 'member')",
                (organization_id, user_id),
            )
        contexts = [
            Context(
                user_id=user_id,
                github_user_id=-360 - number,
                organization_id=organization_id,
                role="member",
            )
            for number, user_id in ((1, member), (2, leaver))
        ]
        with organization_scope(connection, organization_id):
            tokens = [issue(connection, context) for context in contexts]
        assert context_for(connection, tokens[0]) == contexts[0]
        assert context_for(connection, tokens[0] + "x") is None
        connection.execute(
            "DELETE FROM memberships WHERE user_id = %s AND organization_id = %s",
            (leaver, organization_id),
        )
        assert context_for(connection, tokens[1]) is None
        connection.execute(
            "UPDATE mcp_tokens SET expires_at = now() WHERE user_id = %s", (member,)
        )
        assert context_for(connection, tokens[0]) is None
        connection.rollback()
    print("mcp tokens smoke: ok")
