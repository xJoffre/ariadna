from datetime import timedelta
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from ariadna.accounts import AccessDenied

QUERY_EVENTS = ["query", "search", "mcp_search"]
QUERIES_PER_WINDOW = 10
QUERY_WINDOW = timedelta(minutes=1)


def record(
    connection: Connection,
    organization_id: UUID,
    user_id: UUID,
    event: str,
    details: dict[str, Any],
) -> None:
    connection.execute(
        "INSERT INTO audit_log (organization_id, user_id, event, details)"
        " VALUES (%s, %s, %s, %s)",
        (organization_id, user_id, event, Jsonb(details)),
    )


def recent_events(
    connection: Connection, user_id: UUID, events: list[str], window: timedelta
) -> int:
    return connection.execute(
        "SELECT count(*) FROM audit_log"
        " WHERE user_id = %s AND event = ANY(%s) AND created_at > now() - %s",
        (user_id, events, window),
    ).fetchone()[0]


def check_quota(connection: Connection, user_id: UUID) -> None:
    if (
        recent_events(connection, user_id, QUERY_EVENTS, QUERY_WINDOW)
        >= QUERIES_PER_WINDOW
    ):
        raise AccessDenied("rate_limited")
